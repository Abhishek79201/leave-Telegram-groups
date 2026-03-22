import asyncio
import threading
import time

from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl.functions.channels import LeaveChannelRequest
from telethon.tl.functions.messages import DeleteChatUserRequest
from telethon.errors import FloodWaitError
from telethon.tl.types import Channel, Chat

from config import API_ID, API_HASH, SESSION_STRING, DELAY_SECONDS

# Shared state
_client = None
_loop = None
_thread = None
_lock = threading.Lock()
_entity_cache = {}  # id -> actual Telethon entity object


def _run_loop(loop):
    asyncio.set_event_loop(loop)
    loop.run_forever()


def run_async(coro):
    """Submit a coroutine to the background loop and block until it completes.
    Lock ensures only one Telethon call runs at a time.
    """
    with _lock:
        future = asyncio.run_coroutine_threadsafe(coro, _loop)
        return future.result()


def start_client():
    """Create and connect the shared client on a background loop. Call once at startup."""
    global _client, _loop, _thread

    if not SESSION_STRING:
        raise RuntimeError(
            "TELEGRAM_SESSION not set. Run 'python setup_session.py' first to generate it."
        )

    _loop = asyncio.new_event_loop()
    _thread = threading.Thread(target=_run_loop, args=(_loop,), daemon=True)
    _thread.start()

    async def _connect():
        global _client
        _client = TelegramClient(StringSession(SESSION_STRING), int(API_ID), API_HASH)
        await _client.connect()
        if not await _client.is_user_authorized():
            raise RuntimeError("Session expired. Run 'python setup_session.py' again.")
        # Build the entity cache at startup
        await _rebuild_cache()

    future = asyncio.run_coroutine_threadsafe(_connect(), _loop)
    future.result()


def is_connected():
    return _client is not None and _client.is_connected()


async def _rebuild_cache():
    """Walk all dialogs and cache the actual entity objects by ID."""
    _entity_cache.clear()
    async for dialog in _client.iter_dialogs():
        entity = dialog.entity
        if isinstance(entity, (Channel, Chat)):
            _entity_cache[entity.id] = entity


async def _fetch_groups():
    # Refresh cache each time preview is called
    await _rebuild_cache()
    groups = []
    for eid, entity in _entity_cache.items():
        if isinstance(entity, Channel):
            groups.append({
                "name": getattr(entity, 'title', '') or '',
                "id": entity.id,
                "type": "channel" if entity.broadcast else "supergroup",
            })
        elif isinstance(entity, Chat):
            groups.append({
                "name": getattr(entity, 'title', '') or '',
                "id": entity.id,
                "type": "group",
            })
    return groups


def get_all_groups():
    return run_async(_fetch_groups())


async def _leave_groups(skip_names):
    groups = await _fetch_groups()
    skip_lower = {n.lower() for n in skip_names}

    left = []
    skipped = []
    errors = []

    for g in groups:
        if g["name"].lower() in skip_lower:
            skipped.append(g["name"])
            continue
        try:
            await _leave_entity(g["id"])
            left.append(g["name"])
        except Exception as e:
            errors.append({"name": g["name"], "error": str(e)})
        await asyncio.sleep(DELAY_SECONDS)

    return {"left": left, "skipped": skipped, "errors": errors}


def leave_groups(skip_names=None):
    if skip_names is None:
        skip_names = []
    return run_async(_leave_groups(skip_names))


async def _leave_entity(group_id):
    """Leave a single group/channel using the cached entity object directly."""
    gid = int(group_id)
    entity = _entity_cache.get(gid)

    if entity is None:
        # Cache miss — refresh and try once more
        await _rebuild_cache()
        entity = _entity_cache.get(gid)

    if entity is None:
        raise RuntimeError(f"Entity with id {gid} not found in any dialog")

    if isinstance(entity, Channel):
        await _client(LeaveChannelRequest(entity))
    elif isinstance(entity, Chat):
        me = await _client.get_me()
        await _client(DeleteChatUserRequest(entity.id, me))

    # Remove from cache after leaving
    _entity_cache.pop(gid, None)


def leave_one(group_id, group_name="unknown"):
    try:
        run_async(_leave_entity(group_id))
        return {"status": "left", "name": group_name}
    except FloodWaitError as e:
        return {"status": "flood", "wait": e.seconds, "name": group_name}

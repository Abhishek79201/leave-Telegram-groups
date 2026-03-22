import os
from datetime import datetime, timezone

from flask import Flask, jsonify, request

from config import API_ID, API_HASH, PORT

app = Flask(__name__)


def _check_credentials():
    if not API_ID or not API_HASH:
        return jsonify({
            "error": "TELEGRAM_API_ID and TELEGRAM_API_HASH must be set in .env"
        }), 500
    return None


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


@app.route("/session-status", methods=["GET"])
def session_status():
    from telethon_client import is_connected
    return jsonify({"connected": is_connected()})


@app.route("/preview", methods=["GET"])
def preview():
    err = _check_credentials()
    if err:
        return err
    try:
        from telethon_client import get_all_groups
        groups = get_all_groups()
        return jsonify({"total": len(groups), "groups": groups})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/leave", methods=["POST"])
def leave():
    err = _check_credentials()
    if err:
        return err
    try:
        body = request.get_json(silent=True) or {}
        skip = body.get("skip", [])

        from telethon_client import leave_groups
        result = leave_groups(skip_names=skip)

        return jsonify({
            "status": "done",
            "left_count": len(result["left"]),
            "skipped_count": len(result["skipped"]),
            "error_count": len(result["errors"]),
            "left": result["left"],
            "skipped": result["skipped"],
            "errors": result["errors"],
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/leave-one", methods=["POST"])
def leave_one_endpoint():
    err = _check_credentials()
    if err:
        return err
    body = request.get_json(silent=True) or {}
    group_id = body.get("id")
    group_name = body.get("name", "unknown")
    group_type = body.get("type", "channel")

    if group_id is None:
        return jsonify({"status": "error", "name": group_name, "error": "Missing 'id' in request body"}), 400

    try:
        from telethon_client import leave_one
        result = leave_one(group_id, group_name)
        if result["status"] == "flood":
            return jsonify(result), 429
        return jsonify(result)
    except Exception as e:
        return jsonify({"status": "error", "name": group_name, "error": str(e)}), 500


if __name__ == "__main__":
    if not API_ID or not API_HASH:
        print("WARNING: TELEGRAM_API_ID or TELEGRAM_API_HASH not set.")
        print("Copy .env.example to .env and fill in your credentials.")
        print("Get them from https://my.telegram.org/apps")
    else:
        from telethon_client import start_client
        start_client()
        print("Telegram client connected.")

    print(f"Starting server on http://0.0.0.0:{PORT}")
    app.run(host="0.0.0.0", port=PORT, debug=False)

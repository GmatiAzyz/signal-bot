
import json
import urllib.request

from .http import get_json


class Telegram:
    def __init__(self, token):
        self._base = f"https://api.telegram.org/bot{token}/"

    def updates(self, offset):
        return get_json(
            self._base + "getUpdates",
            {"offset": offset, "timeout": 30},
        )["result"]

    def send(self, chat_id, text, markup=None):
        params = {
            "chat_id": chat_id,
            "text": text,
        }
        if markup:
            params["reply_markup"] = json.dumps(markup)

        get_json(self._base + "sendMessage", params)

    def edit(self, chat_id, message_id, text, markup=None):
        params = {
            "chat_id": chat_id,
            "message_id": message_id,
            "text": text,
        }

        if markup:
            params["reply_markup"] = json.dumps(markup)

        get_json(self._base + "editMessageText", params)

    def send_photo(self, chat_id, path, caption):
        boundary = "signalbot-boundary"
        body = b""

        for name, value in (("chat_id", chat_id), ("caption", caption)):
            body += (
                f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"'
                f"\r\n\r\n{value}\r\n"
            ).encode()

        with open(path, "rb") as f:
            body += (
                f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; '
                'filename="chart.png"\r\nContent-Type: image/png\r\n\r\n'
            ).encode() + f.read()

        body += f"\r\n--{boundary}--\r\n".encode()

        request = urllib.request.Request(
            self._base + "sendPhoto",
            body,
            {"Content-Type": f"multipart/form-data; boundary={boundary}"},
        )
        urllib.request.urlopen(request, timeout=60).close()

    def answer(self, callback_id):
        get_json(
            self._base + "answerCallbackQuery",
            {"callback_query_id": callback_id},
        )

    def set_commands(self, commands):
        get_json(
            self._base + "setMyCommands",
            {"commands": json.dumps(commands)},
        )


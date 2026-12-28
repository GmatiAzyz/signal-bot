import logging
import time

from .config import load_config
from .menu import COMMANDS, respond
from .scanner import scan
from .storage import State
from .telegram import Telegram

log = logging.getLogger("signalbot")


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    config = load_config()
    telegram, state = Telegram(config.token), State(config.state_file)

    def send(text, markup=None):
        telegram.send(config.chat_id, text, markup)

    def photo(path, caption):
        telegram.send_photo(config.chat_id, path, caption)

    try:
        telegram.set_commands(COMMANDS)
    except Exception as error:
        log.warning("could not set commands: %s", type(error).__name__)

    offset, last_scan = 0, 0.0
    log.info("Bot running")
    while True:
        try:
            for update in telegram.updates(offset):
                offset = update["update_id"] + 1
                button = update.get("callback_query")
                message = (button or update).get("message", {})
                chat = str(message.get("chat", {}).get("id", ""))
                text = button.get("data") if button else message.get("text")
                if not text:
                    continue
                if not config.chat_id:
                    log.info("Your CHAT_ID is %s", chat)
                elif chat == config.chat_id:
                    if button:
                        telegram.answer(button["id"])
                    respond(text, state, send, photo=photo)
            if config.chat_id and time.time() - last_scan >= config.scan_every:
                last_scan = time.time()
                scan(state, send, photo=photo)
        except KeyboardInterrupt:
            break
        except Exception as error:
            # Only the type: URLs in errors can contain the bot token.
            log.error("loop error: %s", type(error).__name__)
            time.sleep(5)


if __name__ == "__main__":
    main()

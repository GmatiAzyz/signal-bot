
import logging
import time

from .config import load_config
from .menu import COMMANDS, respond
from .scanner import scan
from .storage import State
from .telegram import Telegram

log = logging.getLogger("signalbot")


def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )

    config = load_config()
    telegram = Telegram(config.token)
    state = State(config.state_file)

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
                text = (
                    button.get("data")
                    if button
                    else message.get("text")
                )

                if not text:
                    continue

                if not config.chat_id:
                    log.info("Your CHAT_ID is %s", chat)
                    continue

                if chat != config.chat_id:
                    continue

                edit = None

                if button:
                    telegram.answer(button["id"])

                    message_id = message.get("message_id")

                    if message_id is not None:
                        def edit_message(text, markup=None):
                            return telegram.edit(
                                chat,
                                message_id,
                                text,
                                markup,
                            )

                        edit = edit_message

                respond(
                    text,
                    state,
                    send,
                    photo=photo,
                    edit=edit,
                )

            if config.chat_id and time.time() - last_scan >= config.scan_every:
                last_scan = time.time()
                scan(state, send, photo=photo)

        except KeyboardInterrupt:
            break

        except Exception as error:
            # Only log the exception type. URLs can contain the bot token.
            log.error("loop error: %s", type(error).__name__)
            time.sleep(5)


if __name__ == "__main__":
    main()


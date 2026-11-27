# Zeus Studio Bot - (c) Ahmed Esmat. MIT License.
"""Zeus Studio Telegram bot: topic in -> vertical reel out."""
import asyncio
import os

from . import config, messages, voices
from .jobs import RenderQueue
from .api_bridge import BRIDGE
from .render_job import build_reel_for_topic, pick_format, TEMPLATE_LABELS

def build_application():
    from telegram import Update
    from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

    config.validate()
    queue = RenderQueue()

    async def cmd_start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(messages.WELCOME)

    async def cmd_help(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        await update.message.reply_text(messages.HELP)

    async def cmd_voice(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        chat_id = update.effective_chat.id
        if ctx.args and ctx.args[0].isdigit():
            picked = voices.set_voice(chat_id, int(ctx.args[0]))
            if picked:
                await update.message.reply_text(messages.VOICE_SET % picked[1])
            else:
                await update.message.reply_text(messages.VOICE_BAD)
            return
        await update.message.reply_text(voices.menu_text(chat_id))

    async def cmd_story(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        topic = " ".join(ctx.args) or "حكاية"
        from zeus_studio import stories
        import hashlib
        seed = int(hashlib.md5(topic.encode()).hexdigest(), 16) % (10 ** 9)
        s = stories.generate(seed=seed)
        text = "\n".join(x["text"] for x in s["scenes"])
        await update.message.reply_text(
            messages.STORY_ONLY % (text, s.get("hook"), s.get("question")))

    async def on_topic(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
        topic = (update.message.text or "").strip()
        if not topic:
            return
        chat_id = update.effective_chat.id
        if queue.is_busy(chat_id):
            await update.message.reply_text(messages.BUSY)
            return
        fmt = pick_format(topic)
        await update.message.reply_text(
            messages.ACK % (topic, TEMPLATE_LABELS.get(fmt, fmt)))

        async def job(cid):
            workdir = os.path.join(config.WORK_ROOT, str(cid))
            out_path = os.path.join(config.OUT_ROOT, "reel_%s.mp4" % cid)
            os.makedirs(workdir, exist_ok=True)
            os.makedirs(config.OUT_ROOT, exist_ok=True)
            loop = asyncio.get_running_loop()
            try:
                res = await loop.run_in_executor(
                    None, build_reel_for_topic, topic, workdir, out_path,
                    config.RENDER_PRESET, config.RENDER_CRF, config.MAX_SCENES,
                    voices.current(cid), fmt)
            except Exception:
                await ctx.bot.send_message(cid, messages.FAIL)
                return
            with open(res["out"], "rb") as f:
                await ctx.bot.send_video(
                    cid, f, caption=messages.DONE_CAPTION % res["title"],
                    supports_streaming=True)
            await ctx.bot.send_message(cid, " ".join(res["hashtags"]))

        position = await queue.submit(chat_id, job)
        if position > 0:
            await update.message.reply_text(messages.QUEUED % position)

    app = Application.builder().token(config.BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("help", cmd_help))
    app.add_handler(CommandHandler("story", cmd_story))
    app.add_handler(CommandHandler("voice", cmd_voice))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_topic))
    async def _post_init(_app):
        import asyncio as _aio
        queue.start()
        BRIDGE.attach(_aio.get_running_loop(), queue)
    app.post_init = _post_init
    return app

def main():
    app = build_application()
    app.run_polling()

if __name__ == "__main__":
    main()

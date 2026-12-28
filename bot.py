import asyncio
import logging
import os
import random
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiohttp import web

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "123456789"))

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

games = {}
users_db = set()

ROLES = {
    "don": "🤵🏻 Don (Mafia sardori)",
    "mafia": "🕵🏻‍♂️ Mafia",
    "com": "🕵🏻‍♀️ Komissar Katani",
    "doc": "👨🏻‍⚕️ Doktor",
    "peace": "👨🏼 Tinch aholi"
}

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    users_db.add(message.from_user.id)
    if message.chat.type == "private":
        me = await bot.get_me()
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="➕ Guruhga qo'shish", url=f"https://t.me{me.username}?startgroup=true")]
        ])
        await message.answer(
            f"👋 Salom, <b>{message.from_user.full_name}</b>!\n\n"
            f"🎭 <b>Apex Mafia Uz</b> o‘yin botiga xush kelibsiz!\n"
            f"O‘ynash uchun meni guruhingizga qo‘shing, admin bering va <code>/game</code> buyrug‘ini yuboring.",
            parse_mode="HTML",
            reply_markup=kb
        )

@dp.message(Command("rassilka"))
async def cmd_rassilka(message: types.Message):
    if message.from_user.id != ADMIN_ID:
        return
    text = message.text.replace("/rassilka", "").strip()
    if not text:
        await message.answer("Xabar matnini yozing. Masalan:\n<code>/rassilka Bugun soat 21:00 da katta o'yin!</code>", parse_mode="HTML")
        return
    count = 0
    for uid in list(users_db):
        try:
            await bot.send_message(uid, text, parse_mode="HTML")
            count += 1
            await asyncio.sleep(0.05)
        except Exception:
            pass
    await message.answer(f"✅ Xabar <b>{count}</b> ta foydalanuvchiga yuborildi!", parse_mode="HTML")

@dp.message(Command("game"))
async def cmd_game(message: types.Message):
    if message.chat.type == "private":
        await message.answer("❗️ O‘yin faqat guruhlarda o‘ynaladi!")
        return
    chat_id = message.chat.id
    if chat_id in games:
        await message.answer("⚠️ Bu guruhda o‘yin allaqachon boshlangan!")
        return

    games[chat_id] = {"players": {}, "status": "reg", "night_actions": {}, "votes": {}}
    me = await bot.get_me()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ O'yinga qo'shilish", url=f"https://t.me{me.username}?start=join_{chat_id}")]
    ])
    msg = await message.answer(
        "🎲 <b>Ro‘yxatdan o‘tish boshlandi!</b>\n"
        "O‘yinda qatnashish uchun quyidagi tugmani bosing (kamida 4 kishi kerak).\n\n"
        "👥 Ro‘yxatdagilar: <i>Hozircha hech kim yo‘q</i>",
        parse_mode="HTML",
        reply_markup=kb
    )
    games[chat_id]["reg_msg_id"] = msg.message_id

@dp.message(F.text.startswith("/start join_"))
async def join_game_via_pm(message: types.Message):
    users_db.add(message.from_user.id)
    try:
        chat_id = int(message.text.split("_")[1])
    except Exception:
        return

    if chat_id not in games or games[chat_id]["status"] != "reg":
        await message.answer("❌ Ro‘yxatdan o‘tish tugagan yoki o‘yin topilmadi.")
        return

    uid = message.from_user.id
    name = message.from_user.first_name
    if uid in games[chat_id]["players"]:
        await message.answer("✅ Siz allaqachon ro‘yxatdasiz!")
        return

    games[chat_id]["players"][uid] = {"name": name, "role": None, "alive": True}
    await message.answer("🎉 Siz o‘yinga qo‘shildingiz! Guruhga qayting.")

    plist = "\n".join([f"{i+1}. <a href='tg://user?id={k}'>{v['name']}</a>" for i, (k, v) in enumerate(games[chat_id]["players"].items())])
    me = await bot.get_me()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ O'yinga qo'shilish", url=f"https://t.me{me.username}?start=join_{chat_id}")]
    ])
    try:
        await bot.edit_message_text(
            f"🎲 <b>Ro‘yxatdan o‘tish davom etmoqda!</b>\n"
            f"O‘yinni boshlash uchun admin <code>/start_game</code> yozsin.\n\n"
            f"👥 <b>O‘yinchilar ({len(games[chat_id]['players'])}):</b>\n{plist}",
            chat_id=chat_id,
            message_id=games[chat_id]["reg_msg_id"],
            parse_mode="HTML",
            reply_markup=kb
        )
    except Exception:
        pass

@dp.message(Command("start_game"))
async def cmd_start_game(message: types.Message):
    chat_id = message.chat.id
    if chat_id not in games or games[chat_id]["status"] != "reg":
        return
    players = list(games[chat_id]["players"].keys())
    if len(players) < 4:
        await message.answer("❗️ O‘yin boshlanishi uchun kamida <b>4 ta o‘yinchi</b> kerak!", parse_mode="HTML")
        return

    games[chat_id]["status"] = "playing"
    random.shuffle(players)
    roles_pool = ["don", "com", "doc"] + ["mafia"] * max(0, (len(players) // 4) - 1)
    while len(roles_pool) < len(players):
        roles_pool.append("peace")
    random.shuffle(roles_pool)

    for uid, role in zip(players, roles_pool):
        games[chat_id]["players"][uid]["role"] = role
        try:
            await bot.send_message(uid, f"🎭 Sizning rolingiz: <b>{ROLES[role]}</b>", parse_mode="HTML")
        except Exception:
            pass

    await message.answer("🌃 <b>O‘yin boshlandi!</b> Barcha rollar shaxsiy xabarda yuborildi.\nTinch aholi uxlaydi, Mafia uyg‘onadi...", parse_mode="HTML")
    await night_phase(chat_id)

async def night_phase(chat_id: int):
    if chat_id not in games:
        return
    g = games[chat_id]
    g["night_actions"] = {}
    alive = {k: v for k, v in g["players"].items() if v["alive"]}

    for uid, info in alive.items():
        role = info["role"]
        if role in ["don", "mafia", "com", "doc"]:
            btns = [
                [InlineKeyboardButton(text=v["name"], callback_data=f"act_{chat_id}_{role}_{k}")]
                for k, v in alive.items() if k != uid or role == "doc"
            ]
            prompt = {
                "don": "🔫 Kimni o‘ldirasiz?",
                "mafia": "🔫 Don bilan kimni o‘ldirasiz?",
                "com": "🔍 Kimni tekshirasiz?",
                "doc": "💉 Kimni davolaysiz?"
            }[role]
            try:
                await bot.send_message(uid, prompt, reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))
            except Exception:
                pass

    await asyncio.sleep(25)
    await day_phase(chat_id)

@dp.callback_query(F.data.startswith("act_"))
async def handle_night_action(call: types.CallbackQuery):
    _, chat_id, role, target_id = call.data.split("_")
    chat_id, target_id = int(chat_id), int(target_id)
    if chat_id in games:
        games[chat_id]["night_actions"][role] = target_id
        if role == "com":
            t_role = games[chat_id]["players"][target_id]["role"]
            is_maf = "🕵🏻‍♂️ MAFIA!" if t_role in ["don", "mafia"] else "👨🏼 Tinch aholi."
            await call.message.edit_text(f"🔍 Tekshiruv natijasi: <b>{is_maf}</b>", parse_mode="HTML")
        else:
            await call.message.edit_text("✅ Tanlovingiz qabul qilindi!")

async def day_phase(chat_id: int):
    if chat_id not in games:
        return
    g = games[chat_id]
    actions = g["night_actions"]
    victim = actions.get("don") or actions.get("mafia")
    healed = actions.get("doc")

    report = "☀️ <b>Tong otdi!</b>\n"
    if victim and victim != healed:
        g["players"][victim]["alive"] = False
        vname = g["players"][victim]["name"]
        vrole = ROLES[g["players"][victim]["role"]]
        report += f"💀 Tunda <b>{vname}</b> ({vrole}) o‘ldirildi!"
    else:
        report += "🕊 Tunda hech kim halok bo‘lmadi!"

    await bot.send_message(chat_id, report, parse_mode="HTML")
    if await check_winner(chat_id):
        return

    g["votes"] = {}
    alive = {k: v for k, v in g["players"].items() if v["alive"]}
    btns = [[InlineKeyboardButton(text=f"🚫 {v['name']}", callback_data=f"vote_{chat_id}_{k}")] for k, v in alive.items()]
    await bot.send_message(chat_id, "🗣 <b>Muhokama va ovoz berish boshlandi!</b>\nKimni osish kerak? (25 soniya)", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=btns))

    await asyncio.sleep(25)
    if chat_id not in games:
        return

    if g["votes"]:
        counts = {}
        for target in g["votes"].values():
            counts[target] = counts.get(target, 0) + 1
        hanged = max(counts, key=counts.get)
        g["players"][hanged]["alive"] = False
        hname = g["players"][hanged]["name"]
        hrole = ROLES[g["players"][hanged]["role"]]
        await bot.send_message(chat_id, f"⚖️ Aholi qarori bilan <b>{hname}</b> ({hrole}) o‘yindan chetlatildi!", parse_mode="HTML")
    else:
        await bot.send_message(chat_id, "🤷🏻‍♂️ Hech kim ovoz bermadi, hech kim osilmadi.")

    if not await check_winner(chat_id):
        await bot.send_message(chat_id, "🌃 <b>Tun tushdi...</b>", parse_mode="HTML")
        await night_phase(chat_id)

@dp.callback_query(F.data.startswith("vote_"))
async def handle_vote(call: types.CallbackQuery):
    _, chat_id, target_id = call.data.split("_")
    chat_id, target_id = int(chat_id), int(target_id)
    uid = call.from_user.id
    if chat_id in games and uid in games[chat_id]["players"] and games[chat_id]["players"][uid]["alive"]:
        games[chat_id]["votes"][uid] = target_id
        await call.answer("✅ Ovozingiz qabul qilindi!", show_alert=False)
    else:
        await call.answer("❌ Siz ovoz bera olmaysiz!", show_alert=True)

async def check_winner(chat_id: int) -> bool:
    g = games[chat_id]
    alive = [v for v in g["players"].values() if v["alive"]]
    mafias = [p for p in alive if p["role"] in ["don", "mafia"]]
    peace = [p for p in alive if p["role"] not in ["don", "mafia"]]

    if not mafias:
        await bot.send_message(chat_id, "🏆 <b>TINCH AHOLI G‘ALABA QOZONDI!</b> Barcha mafiyalar yo‘q qilindi.", parse_mode="HTML")
        del games[chat_id]
        return True
    if len(mafias) >= len(peace):
        await bot.send_message(chat_id, "🏆 <b>MAFIA G‘ALABA QOZONDI!</b> Shahar mafiya qo‘liga o‘tdi.", parse_mode="HTML")
        del games[chat_id]
        return True
    return False

@dp.message(Command("stop"))
async def cmd_stop(message: types.Message):
    if message.chat.id in games:
        del games[message.chat.id]
        await message.answer("🛑 O‘yin to‘xtatildi.")

async def handle_web(request):
    return web.Response(text="Apex Mafia Bot is running!")

async def main():
    app = web.Application()
    app.router.add_get("/", handle_web)
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8000))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())

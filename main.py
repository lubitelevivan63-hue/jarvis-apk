import os, gc, re, time, json, random, collections, threading
from kivy.app import App
from kivy.clock import Clock, mainthread
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.widget import Widget
from kivy.graphics import Color, Ellipse, Line
from kivy.core.window import Window
from kivy.utils import escape_markup

IS_ANDROID = ("ANDROID_ARGUMENT" in os.environ) or ("ANDROID_ROOT" in os.environ)
if IS_ANDROID:
    from jnius import autoclass
    from jnius import cast
    from android.permissions import check_permission, request_permissions, Permission
    from android.storage import app_storage_path

def storage_dir():
    return app_storage_path() if IS_ANDROID else os.path.dirname(os.path.abspath(__file__))

CONTACTS_FILE = os.path.join(storage_dir(), "contacts.json")
NOTES_FILE = os.path.join(storage_dir(), "notes.json")
DEFAULT_CONTACTS = {"мама": "+79000000001", "папа": "+79000000002", "брат": "+79000000003"}

def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as source:
            return json.load(source)
    except (OSError, json.JSONDecodeError):
        return default

def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    temp_path = f"{path}.tmp"
    with open(temp_path, "w", encoding="utf-8") as target:
        json.dump(data, target, ensure_ascii=False, indent=2)
    os.replace(temp_path, path)

def load_contacts():
    contacts = load_json(CONTACTS_FILE, None)
    if isinstance(contacts, dict) and all(
        isinstance(name, str) and isinstance(number, str)
        for name, number in contacts.items()
    ):
        return contacts
    return DEFAULT_CONTACTS.copy()

def save_contacts(data):
    if not isinstance(data, dict) or not all(
        isinstance(name, str) and isinstance(number, str)
        for name, number in data.items()
    ):
        raise ValueError("Contacts must be a dictionary of names and phone numbers.")
    save_json(CONTACTS_FILE, data)

def load_notes():
    notes = load_json(NOTES_FILE, [])
    return [note for note in notes if isinstance(note, str)] if isinstance(notes, list) else []

def save_notes(items):
    if not isinstance(items, list) or not all(isinstance(item, str) for item in items):
        raise ValueError("Notes must be a list of strings.")
    save_json(NOTES_FILE, items)

def normalize_answer(value):
    value = str(value).casefold().replace("ё", "е")
    words = re.findall(r"\w+", value, flags=re.UNICODE)
    words = [word for word in words if word not in {"год", "года", "году"}]
    return "".join(words)

def answer_matches(answer, expected):
    normalized_answer = normalize_answer(answer)
    return bool(normalized_answer) and normalized_answer == normalize_answer(expected)

def find_contact_number(contacts, target):
    normalized_target = normalize_answer(target)
    if not normalized_target or not isinstance(contacts, dict):
        return None
    for name, number in contacts.items():
        normalized_name = normalize_answer(name)
        if normalized_name == normalized_target:
            return number
    for name, number in contacts.items():
        normalized_name = normalize_answer(name)
        if len(normalized_name) >= 3 and normalized_name[:3] in normalized_target:
            return number
    return None

HIST_FACTS = (
    "БАЗА ИСТОРИИ РФ: 862 — призвание варягов; 882 — объединение Новгорода и Киева; 988 — Крещение Руси; "
    "1097 — Любечский съезд; 1147 — первое упоминание Москвы; 1240 — Невская битва; 1242 — Ледовое побоище; "
    "1380 — Куликовская битва; 1480 — стояние на Угре; 1497 — Судебник Ивана III; 1547 — венчание Ивана IV на царство; "
    "1612 — освобождение Москвы Мининым и Пожарским; 1613 — избрание Михаила Романова; 1649 — Соборное уложение; "
    "1700-1721 — Северная война (1709 Полтава, 1721 Ништадтский мир); 1812 — Бородинская битва; 1825 — декабристы; "
    "1861 — отмена крепостного права; 1917 — революции; 1922 — образование СССР; 1941-1945 — ВОВ (22.06.1941, 09.05.1945); "
    "12.04.1961 — полёт Гагарина; 1991 — распад СССР; 12.12.1993 — Конституция РФ."
)

SOC_FACTS = (
    "БАЗА ОБЩЕСТВОЗНАНИЯ РФ: Налоги: Федеральные (НДС, НДФЛ, налог на прибыль, акцизы, НДПИ, водный, госпошлина); "
    "Региональные (транспортный, на имущество организаций, на игорный бизнес); Местные (земельный, на имущество физлиц, торговый сбор). "
    "Полномочия: Президент (помилование, гражданство, военная доктрина); Госдума (амнистия, глава ЦБ, законы); "
    "Совет Федерации (границы субъектов, военное/ЧС положение, судьи КС и ВС); Правительство (федеральный бюджет, госсобственность). "
    "Доходы факторов: труд-зарплата, земля-рента, капитал-процент, предпринимательство-прибыль, информация-роялти."
)

FORMULAS_DB = {
    "матем": "[МАТЕМАТИКА]\n• (a±b)² = a² ± 2ab + b²; a²-b² = (a-b)(a+b); D = b²-4ac; x₁,₂ = (-b ± √D)/2a\n• sin²α + cos²α = 1; sin(2α) = 2sinα·cosα; (x^n)' = n·x^(n-1); (sin x)' = cos x; (e^x)' = e^x\n• S_треуг = ½ah; S_круга = πR²; V_шара = 4/3·πR³",
    "физик": "[ФИЗИКА]\n• v = v₀+at; S = v₀t+at²/2; F = ma; p = mv; E_к = mv²/2; E_п = mgh\n• pV = νRT; Q = cmΔT; I = U/R; P = UI = I²R; F_А = BIL·sinα; E = hν",
    "хими": "[ХИМИЯ]\n• n = m/M = V/V_m (22,4 л/моль) = N/N_A (6,02·10²³); ω = (m_в / m_р-ра)·100%\n• Алканы CₙH₂ₙ₊₂; Алкены CₙH₂ₙ; Алкины CₙH₂ₙ₋₂; Арены CₙH₂ₙ₋₆"
}
EXAM_BANK = [
    ("Год Крещения Руси князем Владимиром?", "988"),
    ("Год Куликовской битвы?", "1380"),
    ("Год стояния на реке Угре?", "1480"),
    ("Год отмены крепостного права в России?", "1861"),
    ("Дата начала Великой Отечественной войны?", "22 июня 1941"),
    ("К какому виду налогов относится транспортный налог?", "региональным"),
    ("К какому виду налогов относится земельный налог?", "местным"),
    ("Кто в РФ объявляет амнистию?", "Государственная Дума"),
    ("Кто в РФ осуществляет помилование?", "Президент"),
    ("Факторный доход от капитала?", "процент"),
    ("Факторный доход от земли?", "рента")
]

CHAT_HISTORY = collections.deque(maxlen=4)
FAST_QA_CACHE = {}
EXAM_ACTIVE, EXAM_ANSWER = False, ""
is_speaking = False
ANDROID_TTS = None

def init_android_tts():
    global ANDROID_TTS
    if not IS_ANDROID: return
    try:
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
        Locale = autoclass("java.util.Locale")
        ANDROID_TTS = TextToSpeech(PythonActivity.mActivity, None)
        time.sleep(0.5)
        ANDROID_TTS.setLanguage(Locale("ru", "RU"))
        ANDROID_TTS.setPitch(0.72)
        ANDROID_TTS.setSpeechRate(0.96)
    except Exception as e:
        print("TTS err:", e)

def speak(text):
    global is_speaking
    clean = re.sub(r'[*_#`\[\]]+', '', text).strip()
    if not clean: return
    def _s():
        global is_speaking
        is_speaking = True
        try:
            if IS_ANDROID and ANDROID_TTS is not None:
                TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
                ANDROID_TTS.speak(clean[:450], TextToSpeech.QUEUE_ADD, None, "jarvis_utt")
                time.sleep(max(1.2, len(clean) * 0.065))
        finally:
            is_speaking = False
    threading.Thread(target=_s, daemon=True).start()

def android_hw(action_type, param=""):
    if not IS_ANDROID: return False
    try:
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent, Uri, Context = autoclass("android.content.Intent"), autoclass("android.net.Uri"), autoclass("android.content.Context")
        act = PythonActivity.mActivity
        if action_type == "call":
            act.startActivity(Intent(Intent.ACTION_DIAL, Uri.parse(f"tel:{param}"))); return True
        elif action_type == "whatsapp":
            num = re.sub(r'\D', '', param)
            act.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(f"https://wa.me{num}" if num else "https://wa.me"))); return True
        elif action_type == "telegram":
            act.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://t.me"))); return True
        elif action_type == "torch":
            cm = act.getSystemService(Context.CAMERA_SERVICE)
            cm.setTorchMode(cm.getCameraIdList()[0], param == "on"); return True
        elif action_type == "alarm":
            AlarmClock = autoclass("android.provider.AlarmClock")
            hh, mm = map(int, param.split(":"))
            it = Intent(AlarmClock.ACTION_SET_ALARM).putExtra(AlarmClock.EXTRA_HOUR, hh).putExtra(AlarmClock.EXTRA_MINUTES, mm).putExtra(AlarmClock.EXTRA_MESSAGE, "J.A.R.V.I.S.")
            act.startActivity(it); return True
        elif action_type == "brightness":
            lp = act.getWindow().getAttributes(); lp.screenBrightness = float(param); act.getWindow().setAttributes(lp); return True
    except Exception as e:
        print("HW err:", e)
    return False

def ask_smart_ai(messages):
    import urllib.request
    try:
        req = urllib.request.Request(
            "https://pollinations.ai",
            data=json.dumps({"messages": messages, "model": "openai", "seed": 42}).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            txt = resp.read().decode("utf-8", errors="ignore").strip()
            if txt:
                return txt.replace("**", "").strip()
    except Exception:
        pass
    return "Сэр, проверьте интернет для сложного запроса либо используйте встроенные базы ЕГЭ, формулы и команды телефона."


def solve_test_verified(query, facts):
    p1 = f"{facts}\n\nЗАДАНИЕ:\n{query}\n\nСверь с фактами и напиши ОТВЕТ и краткий РАЗБОР."
    draft = ask_smart_ai([{"role": "system", "content": "Ты — эксперт ЕГЭ по Истории и Обществознанию. Отвечай от первого лица («я») строго по фактам."}, {"role": "user", "content": p1}])
    p2 = f"ЗАДАНИЕ: {query}\nЧЕРНОВИК: {draft}\n\nПроверь на ошибки и выведи строго:\nОТВЕТ: [цифры/буквы]\nРАЗБОР: [1-2 предложения]"
    return ask_smart_ai([{"role": "system", "content": "Ты — контролёр ЕГЭ. Говори от первого лица («я»)."}, {"role": "user", "content": p2}])
class ArcReactorWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.angle = 0
        Clock.schedule_interval(self.update_anim, 1.0 / 24.0)

    def update_anim(self, dt):
        self.canvas.clear()
        cx, cy = self.center_x, self.center_y
        r = min(self.width, self.height) * 0.36
        col = (0, 0.9, 0.46, 1) if is_speaking else (0, 0.9, 1, 1)
        with self.canvas:
            Color(*col)
            Line(circle=(cx, cy, r), width=2)
            Line(circle=(cx, cy, r * 0.72, self.angle, self.angle + 110), width=2.5)
            Line(circle=(cx, cy, r * 0.72, self.angle + 180, self.angle + 290), width=2.5)
            Ellipse(pos=(cx - r * 0.3, cy - r * 0.3), size=(r * 0.6, r * 0.6))
        self.angle = (self.angle + (12 if is_speaking else 4)) % 360

class JarvisAndroidApp(App):
    def build(self):
        Window.clearcolor = (0.02, 0.04, 0.08, 1)
        if IS_ANDROID:
            request_permissions([Permission.RECORD_AUDIO, Permission.CAMERA, Permission.READ_EXTERNAL_STORAGE, Permission.WRITE_EXTERNAL_STORAGE, Permission.CALL_PHONE])
        root = BoxLayout(orientation="vertical", padding=10, spacing=8)

        top = BoxLayout(size_hint_y=None, height=44, spacing=4)
        top.add_widget(Button(text="ОЗУ", background_color=(0.8, 0.2, 0.2, 1), on_press=self.clean_ram))
        top.add_widget(Button(text="КОНТАКТЫ", background_color=(0.75, 0.55, 0.1, 1), on_press=self.open_contacts))
        top.add_widget(Button(text="КАМЕРА", background_color=(0, 0.6, 0.4, 1), on_press=self.open_cam))
        top.add_widget(Button(text="ШАХМАТЫ", background_color=(0, 0.55, 0.75, 1), on_press=self.open_chess))
        root.add_widget(top)

        root.add_widget(ArcReactorWidget(size_hint_y=None, height=115))

        self.scroll = ScrollView()
        self.chat_lbl = Label(text="", size_hint_y=None, markup=True, color=(0.88, 0.97, 0.98, 1), halign="left", valign="top", font_size="15sp")
        self.chat_lbl.bind(texture_size=lambda inst, val: setattr(inst, 'height', val[1]))
        self.chat_lbl.bind(width=lambda inst, val: setattr(inst, "text_size", (val - 16, None)))
        self.scroll.add_widget(self.chat_lbl)
        root.add_widget(self.scroll)

        bot = BoxLayout(size_hint_y=None, height=54, spacing=6)
        bot.add_widget(Button(text="MIC", size_hint_x=None, width=74, background_color=(0, 0.85, 1, 1), on_press=self.listen_voice))
        self.inp = TextInput(hint_text="Команда или тест ЕГЭ...", multiline=False, background_color=(0.06, 0.1, 0.16, 1), foreground_color=(1, 1, 1, 1))
        self.inp.bind(on_text_validate=self.on_send)
        bot.add_widget(self.inp)
        bot.add_widget(Button(text=">", size_hint_x=None, width=62, background_color=(0, 0.85, 1, 1), on_press=self.on_send))
        root.add_widget(bot)

        threading.Thread(target=init_android_tts, daemon=True).start()
        Clock.schedule_once(lambda dt: self.boot_seq(), 0.8)
        return root

    @mainthread
    def add_log(self, who, text, hex_col="00E5FF"):
        self.chat_lbl.text += f"[b][color={hex_col}][{who}]:[/color][/b] {text}\n\n"
        self.scroll.scroll_y = 0

    def boot_seq(self):
        greet = "Сэр, система J.A.R.V.I.S. на Android откалибрована и готова к работе."
        self.add_log("J.A.R.V.I.S.", greet, "00E5FF")
        speak(greet)
    def clean_ram(self, *args):
        FAST_QA_CACHE.clear(); gc.collect()
        if IS_ANDROID:
            try: autoclass("java.lang.System").gc()
            except Exception: pass
        msg = "Оперативная память очищена, сэр. Защита HyperOS активна."
        self.add_log("SYS [ОЗУ]", msg, "FFD54F"); speak(msg)

    def open_contacts(self, *args):
        box = BoxLayout(orientation="vertical", spacing=8, padding=8)
        ti = TextInput(text="\n".join(f"{k}: {v}" for k, v in load_contacts().items()), multiline=True)
        box.add_widget(ti)
        pop = Popup(title="КОНТАКТЫ ДЛЯ ЗВОНКОВ", content=box, size_hint=(0.9, 0.55))
        def _sv(*a):
            nc = {}
            for ln in ti.text.splitlines():
                if ":" in ln:
                    k, v = ln.split(":", 1)
                    nc[k.strip().lower()] = v.strip()
            save_contacts(nc); self.add_log("SYS", "Контакты сохранены.", "FFD54F"); pop.dismiss()
        box.add_widget(Button(text="СОХРАНИТЬ", size_hint_y=None, height=44, on_press=_sv))
        pop.open()

    def open_cam(self, *args):
        if not IS_ANDROID: return
        try:
            from plyer import camera
            out_img = os.path.join(storage_dir(), "cam_test.jpg")
            camera.take_picture(filename=out_img, on_complete=lambda p: self.add_log("SYS", f"Снимок сохранён: {p}", "00E676"))
        except Exception as e:
            self.add_log("SYS", f"Камера: {e}", "FF5252")

    def listen_voice(self, *args):
        if not IS_ANDROID: return
        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            RecognizerIntent = autoclass("android.speech.RecognizerIntent")
            from android import activity
            def on_res(req, res, data):
                if req == 1001 and res == -1 and data is not None:
                    matches = data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)
                    if matches and matches.size() > 0:
                        txt = str(matches.get(0))
                        cmd = re.sub(r'^(?:джарвис|жарвис|jarvis)[,\s]*', '', txt, flags=re.I).strip() or txt
                        self.process_query(cmd[:1].upper() + cmd[1:])
            activity.bind(on_activity_result=on_res)
            intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "ru-RU")
            intent.putExtra(RecognizerIntent.EXTRA_PROMPT, "Слушаю вас, сэр...")
            PythonActivity.mActivity.startActivityForResult(intent, 1001)
        except Exception as e:
            self.add_log("SYS", f"Голосовой ввод: {e}", "FF5252")
    def open_chess(self, *args):
        uni = {"P":"P","R":"R","N":"N","B":"B","Q":"Q","K":"K","p":"p","r":"r","n":"n","b":"b","q":"q","k":"k"}
        vals = {"P":10,"N":30,"B":32,"R":50,"Q":90,"K":900,"p":-10,"n":-30,"b":-32,"r":-50,"q":-90,"k":-900}
        board = [list("rnbqkbnr"), list("pppppppp"), list("........"), list("........"),
                 list("........"), list("........"), list("PPPPPPPP"), list("RNBQKBNR")]
        st = {"sel": None, "moves": []}
        grid = GridLayout(cols=8, rows=8, spacing=1)
        btns = [[None]*8 for _ in range(8)]

        def gen_mvs(bd, w):
            res = []
            for r in range(8):
                for c in range(8):
                    p = bd[r][c]
                    if p == "." or (p.isupper() != w): continue
                    up = p.upper()
                    if up == "P":
                        d = -1 if w else 1
                        if 0 <= r+d < 8 and bd[r+d][c] == ".":
                            res.append(((r,c),(r+d,c)))
                            if r == (6 if w else 1) and bd[r+2*d][c] == ".": res.append(((r,c),(r+2*d,c)))
                        for dc in (-1, 1):
                            if 0 <= r+d < 8 and 0 <= c+dc < 8 and bd[r+d][c+dc] != "." and (bd[r+d][c+dc].isupper() != w): res.append(((r,c),(r+d,c+dc)))
                    elif up == "N":
                        for dr, dc in ((-2,-1),(-2,1),(-1,-2),(-1,2),(1,-2),(1,2),(2,-1),(2,1)):
                            nr, nc = r+dr, c+dc
                            if 0 <= nr < 8 and 0 <= nc < 8 and (bd[nr][nc] == "." or bd[nr][nc].isupper() != w): res.append(((r,c),(nr,nc)))
                    elif up == "K":
                        for dr in (-1,0,1):
                            for dc in (-1,0,1):
                                if dr == 0 and dc == 0: continue
                                nr, nc = r+dr, c+dc
                                if 0 <= nr < 8 and 0 <= nc < 8 and (bd[nr][nc] == "." or bd[nr][nc].isupper() != w): res.append(((r,c),(nr,nc)))
                    else:
                        dirs = ([(-1,0),(1,0),(0,-1),(0,1)] if up in ("R","Q") else []) + ([(-1,-1),(-1,1),(1,-1),(1,1)] if up in ("B","Q") else [])
                        for dr, dc in dirs:
                            nr, nc = r+dr, c+dc
                            while 0 <= nr < 8 and 0 <= nc < 8:
                                if bd[nr][nc] == ".": res.append(((r,c),(nr,nc)))
                                else:
                                    if bd[nr][nc].isupper() != w: res.append(((r,c),(nr,nc)))
                                    break
                                nr += dr; nc += dc
            return res

        def mk_mv(bd, mv):
            nb = [rw[:] for rw in bd]; (r1, c1), (r2, c2) = mv; pc = nb[r1][c1]; nb[r1][c1] = "."
            if pc == "P" and r2 == 0: pc = "Q"
            elif pc == "p" and r2 == 7: pc = "q"
            nb[r2][c2] = pc; return nb

        def refresh():
            tg = {m for m in st["moves"]}
            for r in range(8):
                for c in range(8):
                    pc = board[r][c]
                    btns[r][c].text = "" if pc == "." else uni[pc]
                    btns[r][c].color = (1, 1, 1, 1) if pc.isupper() else (1, 0.35, 0.35, 1)
                    if st["sel"] == (r, c): btns[r][c].background_color = (0, 0.6, 0.5, 1)
                    elif (r, c) in tg: btns[r][c].background_color = (0.1, 0.6, 0.2, 1)
                    else: btns[r][c].background_color = (0.12, 0.22, 0.32, 1) if (r+c)%2==0 else (0.06, 0.11, 0.17, 1)

        def tap(rr, cc):
            nonlocal board
            if st["sel"] and (st["sel"], (rr, cc)) in st["moves"]:
                board = mk_mv(board, (st["sel"], (rr, cc))); st["sel"] = None; st["moves"] = []; refresh()
                mvs = gen_mvs(board, False)
                if mvs:
                    bm = min(mvs, key=lambda m: sum(vals.get(x,0) for rw in mk_mv(board, m) for x in rw) + random.uniform(-1, 1))
                    board = mk_mv(board, bm); refresh()
                return
            if board[rr][cc] != "." and board[rr][cc].isupper():
                st["sel"] = (rr, cc); st["moves"] = [m for m in gen_mvs(board, True) if m == (rr, cc)]
            else: st["sel"] = None; st["moves"] = []
            refresh()

        for r in range(8):
            for c in range(8):
                b = Button(font_size="20sp", bold=True, on_press=lambda inst, rr=r, cc=c: tap(rr, cc))
                btns[r][c] = b; grid.add_widget(b)
        refresh()
        Popup(title="J.A.R.V.I.S. // ШАХМАТЫ", content=grid, size_hint=(0.95, 0.65)).open()

    def on_send(self, *args):
        q = self.inp.text.strip()
        if not q: return
        self.inp.text = ""
        self.process_query(q)
    def process_query(self, user_text):
        global EXAM_ACTIVE, EXAM_ANSWER
        self.add_log("ВЫ", user_text, "00E676")
        low_t = user_text.lower()

        if "очисти память" in low_t or "очисти озу" in low_t:
            self.clean_ram(); return

        if EXAM_ACTIVE and any(w in low_t for w in ("стоп экзамен", "хватит", "выход")):
            EXAM_ACTIVE = False
            msg = "Режим экзаменатора завершён, сэр."
            self.add_log("J.A.R.V.I.S. [ЭКЗАМЕН]", msg); speak(msg); return

        if EXAM_ACTIVE:
            ok = any(part in low_t for part in EXAM_ANSWER.lower().split())
            q_next, a_next = random.choice(EXAM_BANK)
            EXAM_ANSWER = a_next
            verdict = f"Верно, сэр! ({a_next})." if ok else f"Неточно, сэр. Правильный ответ: {a_next}."
            msg = f"{verdict} Следующий вопрос: {q_next}"
            self.add_log("J.A.R.V.I.S. [ЭКЗАМЕН]", msg); speak(msg); return

        if any(w in low_t for w in ("экзамен", "проверь меня", "задай вопрос")):
            EXAM_ACTIVE = True
            q_first, a_first = random.choice(EXAM_BANK)
            EXAM_ANSWER = a_first
            msg = f"Режим экзаменатора активирован. Первый вопрос: {q_first}"
            self.add_log("J.A.R.V.I.S. [ЭКЗАМЕН]", msg); speak(msg); return

        if "формул" in low_t or "справочник" in low_t:
            out = [v for k, v in FORMULAS_DB.items() if k in low_t] or list(FORMULAS_DB.values())
            self.add_log("J.A.R.V.I.S. [ФОРМУЛЫ]", "\n\n".join(out)); speak("Вывел справочник формул, сэр."); return

        if any(w in low_t for w in ("заметк", "покупк", "список", "запиши")):
            if any(w in low_t for w in ("очисти", "удали")):
                save_notes([]); msg = "Заметки очищены, сэр."
                self.add_log("J.A.R.V.I.S. [ЗАМЕТКИ]", msg); speak(msg); return
            if any(w in low_t for w in ("прочитай", "покажи", "какие", "мои заметки")):
                items = load_notes()
                msg = "Список пуст, сэр." if not items else "Ваши записи:\n" + "\n".join(f"{i+1}. {it}" for i, it in enumerate(items))
                self.add_log("J.A.R.V.I.S. [ЗАМЕТКИ]", msg); speak(msg); return
            item_txt = re.sub(r'.*?(?:запиши заметку|добавь в список покупок|запиши|заметка)\s*:?\s*', '', user_text, flags=re.I).strip(" .!?")
            if item_txt:
                items = load_notes(); items.append(item_txt[:1].upper() + item_txt[1:]); save_notes(items)
                msg = f"Записал в память: «{items[-1]}», сэр."
                self.add_log("J.A.R.V.I.S. [ЗАМЕТКИ]", msg); speak(msg); return

        if any(w in low_t for w in ("позвони", "набери")):
            target = re.sub(r'.*?(?:позвони|набери)\s*', '', user_text, flags=re.I).strip(" .!?").lower()
            contacts = load_contacts()
            num = next((v for k, v in contacts.items() if k[:3] in target), target)
            android_hw("call", num)
            msg = f"Набираю {target}, сэр."
            self.add_log("J.A.R.V.I.S. [ТЕЛЕФОН]", msg); speak(msg); return

        if any(w in low_t for w in ("ватсап", "whatsapp", "телеграм", "telegram")):
            is_tg = any(w in low_t for w in ("телеграм", "telegram"))
            android_hw("telegram" if is_tg else "whatsapp")
            app_name = "Telegram" if is_tg else "WhatsApp"
            msg = f"Открываю {app_name}, сэр."
            self.add_log("J.A.R.V.I.S. [СВЯЗЬ]", msg); speak(msg); return

        if "фонарик" in low_t:
            on = "выключ" not in low_t
            android_hw("torch", "on" if on else "off")
            msg = f"Фонарик {'включён' if on else 'выключен'}, сэр."
            self.add_log("J.A.R.V.I.S. [СИСТЕМА]", msg); speak(msg); return

        if "будильник" in low_t:
            tm = re.search(r'(\d{1,2})[:\s.,-]+(\d{2})', user_text)
            if tm:
                t_str = f"{int(tm.group(1))%24:02d}:{int(tm.group(2))%60:02d}"
                android_hw("alarm", t_str)
                msg = f"Будильник установлен на {t_str}, сэр."
            else:
                msg = "Укажите точное время, сэр. Например: 7:30."
            self.add_log("J.A.R.V.I.S. [БУДИЛЬНИК]", msg); speak(msg); return

        if "яркость" in low_t:
            val = 1.0 if any(w in low_t for w in ("максим", "ярче", "100")) else (0.2 if any(w in low_t for w in ("миним", "тише", "убав")) else 0.6)
            android_hw("brightness", str(val))
            msg = f"Яркость экрана установлена на {int(val*100)}%, сэр."
            self.add_log("J.A.R.V.I.S. [ЭКРАН]", msg); speak(msg); return

        def _w():
            is_soc = any(w in low_t for w in ("налог", "полномочи", "госдум", "совет федерац", "конституц", "обществ"))
            is_hist = any(w in low_t for w in ("битва", "войн", "договор", "революц", "в каком году", "истори"))
            is_test = (len(re.findall(r'\b[1-5А-ГA-D][\)\.]', user_text)) >= 2) or is_soc or is_hist or any(w in low_t for w in ("тест", "выбери", "укажи", "реши"))
            if is_test:
                facts = SOC_FACTS if (is_soc and not is_hist) else (HIST_FACTS if (is_hist and not is_soc) else (HIST_FACTS + "\n" + SOC_FACTS))
                ckey = low_t[:120]
                ans = FAST_QA_CACHE.get(ckey) or solve_test_verified(user_text, facts)
                FAST_QA_CACHE[ckey] = ans
                self.add_log("J.A.R.V.I.S. [ВЕРИФИКАТОР ✓]", ans); speak(ans); return

            sys_p = "Говори от первого лица («я»). Ты — ДЖАРВИС (Android), созданный Расихом Шайхелгалиевым. Отвечай кратко и по делу на русском языке."
            ans = ask_smart_ai([{"role": "system", "content": sys_p}, *list(CHAT_HISTORY), {"role": "user", "content": user_text}])
            CHAT_HISTORY.append({"role": "user", "content": user_text})
            CHAT_HISTORY.append({"role": "assistant", "content": ans})
            self.add_log("J.A.R.V.I.S.", ans); speak(ans)

        threading.Thread(target=_w, daemon=True).start()

if __name__ == "__main__":
    JarvisAndroidApp().run()

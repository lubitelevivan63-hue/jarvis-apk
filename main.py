import os, sys, ssl, gc, re, time, json, math, random, hashlib, base64, threading, webbrowser, urllib.request, urllib.parse
from collections import deque
from kivy.app import App
from kivy.clock import Clock, mainthread
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup
from kivy.uix.widget import Widget
from kivy.graphics import Color, Ellipse, Line
from kivy.core.window import Window
from kivy.core.clipboard import Clipboard
from kivy.utils import escape_markup

try:
    ssl._create_default_https_context = ssl._create_unverified_context
except Exception:
    pass

IS_ANDROID = ("ANDROID_ARGUMENT" in os.environ) or ("ANDROID_ROOT" in os.environ)
if IS_ANDROID:
    from jnius import autoclass, cast
    from android.permissions import request_permissions, Permission
    from android.storage import app_storage_path

def storage_dir():
    return app_storage_path() if IS_ANDROID else os.path.dirname(os.path.abspath(__file__))

CONTACTS_FILE = os.path.join(storage_dir(), "contacts.json")
NOTES_FILE = os.path.join(storage_dir(), "notes.json")
VAULT_FILE = os.path.join(storage_dir(), "vault.dat")
DEFAULT_CONTACTS = {"мама": "+79000000001", "папа": "+79000000002", "брат": "+79000000003"}

HARVARD_AND_SCHOOL_KB = {
    "математика": (
        "[ВЫСШАЯ И ШКОЛЬНАЯ МАТЕМАТИКА (Harvard / ЕГЭ 9–11)]: "
        "Матанализ: lim(sin x / x) = 1 (x->0); lim(1 + 1/x)^x = e; (f(g(x)))' = f'(g(x))*g'(x); "
        "ряд Тейлора f(x) = sum(f^(n)(a)/n! * (x-a)^n); формула Ньютона-Лейбница int_a^b f(x)dx = F(b) - F(a). "
        "Линейная алгебра и теорвер: det(2x2) = ad - bc; формула Байеса P(A|B) = P(B|A)*P(A)/P(B); D(X) = E(X^2) - (E(X))^2. "
        "Школа 9–11: D = b^2 - 4ac; sin^2(x)+cos^2(x)=1; cos(2x)=2cos^2(x)-1; log_a(b)=ln(b)/ln(a); c^2 = a^2 + b^2 - 2ab*cos(C); V_шара = 4/3*pi*R^3."
    ),
    "физика": (
        "[ТЕОРЕТИЧЕСКАЯ И ОБЩАЯ ФИЗИКА (MIT / ЕГЭ 9–11)]: "
        "Механика и СТО: F = dp/dt; E_k = mv^2/2; первая космическая v1 = sqrt(GM/R) = 7.9 км/с; E = mc^2 / sqrt(1 - v^2/c^2). "
        "Термодинамика: pV = nu*R*T; dU = Q - A; энтропия dS >= dQ/T; КПД Карно eta = 1 - T2/T1. "
        "Максвелл и квант: F = q(E + [v, B]); ЭДС E_i = -dФ/dt; фотоэффект h*nu = A_вых + mv^2/2; де Бройль lambda = h/p; Гейзенберг dx*dp >= h/(4*pi)."
    ),
    "информатика": (
        "[COMPUTER SCIENCE & АЛГОРИТМЫ (Harvard CS50 / ЕГЭ 9–11)]: "
        "Сложность: бинарный поиск O(log n), QuickSort/MergeSort O(n log n), BFS/DFS O(V + E), Дейкстра O((V+E)log V). "
        "Сети и логика: Шеннон-Хартли C = B*log2(1 + S/N); IPv4 адрес сети = IP & Маска; де Морган: !(A && B) == (!A || !B); SHA-256."
    ),
    "экономика": (
        "[ЭКОНОМИКА И ФИНАНСЫ (Harvard Economics / ЕГЭ 9–11)]: "
        "Макроэкономика: ВВП Y = C + I + G + Xn; кривая Филлипса; монетарная политика ЦБ (ключевая ставка, норма резервов). "
        "Микроэкономика: эластичность Ed = (%dQ)/(%dP); равновесие Нэша; издержки FC и VC; налоги РФ: федеральные (НДС, НДФЛ, прибыль, акцизы), региональные (транспортный), местные (земельный)."
    ),
    "история": (
        "[ВСЕМИРНАЯ И ОТЕЧЕСТВЕННАЯ ИСТОРИЯ (Harvard / ЕГЭ 9–11)]: "
        "Россия: 862 — Рюрик; 988 — Крещение Руси; 1380 — Куликовская битва; 1480 — Угра; 1547 — Иван IV; 1613 — Михаил Романов; 1649 — Соборное уложение; "
        "1700–1721 — Северная война (1709 Полтава); 1812 — Бородино; 1825 — Декабристы; 19.02.1861 — отмена крепостного права; 1917 — революции; 1922 — СССР; 1941–1945 — ВОВ; 1961 — Гагарин; 1991 — распад СССР; 12.12.1993 — Конституция РФ. "
        "Мир: 1215 — Великая хартия вольностей; 1776 — Декларация независимости США; 1789 — Французская революция; 1914–1918 — ПМВ; 1939–1945 — ВМВ; 1945 — ООН."
    ),
    "обществознание": (
        "[ПРАВО, ПОЛИТОЛОГИЯ И ФИЛОСОФИЯ (Harvard / ЕГЭ 9–11)]: "
        "Философия: эмпиризм/рационализм, категорический императив Канта, диалектика Гегеля, критерии истины (практика). "
        "Право РФ: Президент (помилование, гражданство), Госдума (амнистия, законы, глава ЦБ), Совфед (границы регионов, импичмент, судьи КС/ВС), Правительство (бюджет). Дееспособность с 18 лет, УК с 16 (тяжкие с 14)."
    ),
    "химия": (
        "[ОБЩАЯ И ОРГАНИЧЕСКАЯ ХИМИЯ (Harvard / ЕГЭ 9–11)]: "
        "Термохимия: энергия Гиббса dG = dH - T*dS (самопроизвольно при dG < 0); принцип Ле Шателье; Аррениус k = A*exp(-Ea/RT). "
        "Органика: правило Марковникова, реакция Кучерова (алкины -> карбонильные), реакция Зинина (нитробензол -> анилин), серебряное зеркало с [Ag(NH3)2]OH."
    ),
    "биология": (
        "[МОЛЕКУЛЯРНАЯ БИОЛОГИЯ И ГЕНЕТИКА (Harvard / ЕГЭ 9–11)]: "
        "Центральная догма: ДНК -> иРНК -> Белок. Энергообмен: гликолиз (2 АТФ) + митохондрии (36 АТФ) = 38 АТФ. Митоз -> 2n2c; Мейоз -> 1n1c (кроссинговер в профазе I). Закон Харди-Вайнберга: p^2 + 2pq + q^2 = 1."
    ),
    "русский": (
        "[РУССКИЙ ЯЗЫК И РИТОРИКА (ЕГЭ 9–11)]: "
        "Орфография и пунктуация: чередующиеся корни (бер/бир, кас/кос, гар/гор, зар/зор), Н/НН в причастиях и прилагательных, ССП/СПП/БСП. "
        "Ударения ФИПИ: баловАть, включИт, договОр, жалюзИ, звонИт, каталОг, квартАл, красИвее, облегчИть, оптОвый, свЁкла, тОрты, ходАтайство, экспЕрт."
    ),
    "английский": (
        "[ACADEMIC ENGLISH C1–C2 (Harvard / ЕГЭ 9–11)]: "
        "Mixed Conditionals (If I had studied harder, I would be at Harvard now); Inversion (Never have I seen such precision); Subjunctive Mood (I suggest that he be ready). "
        "Vocabulary: albeit, ubiquitous, paradigm, empirical, corroborate, mitigate, juxtaposition, quintessential."
    )
}
CHAT_HISTORY = deque(maxlen=6)
IS_SPEAKING = False
ANDROID_TTS = None
RECORDER = None
IS_RECORDING = False
CURRENT_EXAM_ANSWER = False

# === АНТИБАГ-ЩИТ (WATCHDOG & CRASH PROTECTION) ===
def install_antibug(app_ref):
    def _handle_exc(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        try:
            app_ref.add_log("АНТИБАГ", f"Перехвачен и нейтрализован сбой: {exc_value}", "FFD54F")
        except Exception:
            pass
    sys.excepthook = _handle_exc

def safe_guard(fn):
    def _wrapped(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            print("SafeGuard caught:", e)
            return None
    return _wrapped

# === ОФЛАЙН-БАЗА КООРДИНАТ МОСКВЫ И МО (КОТЕЛЬНИКИ, ЛЮБЕРЦЫ, ЦЕНТР) ===
MSK_OFFLINE_POINTS = {
    "котельники": (55.6743, 37.8582, "м. Котельники / г. Котельники, МО"),
    "мега белая дача": (55.6548, 37.8445, "МЕГА Белая Дача, Котельники"),
    "люберцы": (55.6788, 37.8938, "г. Люберцы, МО"),
    "жулебино": (55.6855, 37.8562, "м. Жулебино, Москва"),
    "красная площадь": (55.7539, 37.6208, "Красная площадь, Москва"),
    "мгу": (55.7039, 37.5287, "МГУ им. М.В. Ломоносова, Москва"),
    "домодедово": (55.4103, 37.9025, "Аэропорт Домодедово"),
    "шереметьево": (55.9726, 37.4146, "Аэропорт Шереметьево"),
    "внуково": (55.5915, 37.2615, "Аэропорт Внуково")
}

def offline_route_msk(destination_text, log_cb, speak_cb):
    dl = destination_text.casefold()
    lat, lon, label = 55.6743, 37.8582, destination_text
    for k, (plat, plon, plabel) in MSK_OFFLINE_POINTS.items():
        if k in dl:
            lat, lon, label = plat, plon, plabel
            break
    if IS_ANDROID:
        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            uri = Uri.parse(f"geo:{lat},{lon}?q={urllib.parse.quote(label)}")
            PythonActivity.mActivity.startActivity(Intent(Intent.ACTION_VIEW, uri))
            msg = f"Офлайн-навигация запущена: {label} ({lat}, {lon})."
            log_cb("НАВИГАТОР МО/МСК", msg, "4DB6AC")
            speak_cb(f"Маршрут построен до точки {label}, сэр.")
            return
        except Exception as e:
            log_cb("НАВИГАТОР", f"Откройте скачанные карты вручную: {label} ({e})", "FFD54F")
    log_cb("НАВИГАТОР МО/МСК", f"Координаты цели: {label} — {lat}, {lon}", "4DB6AC")

def translate_sync(phrase, log_cb, speak_cb):
    clean_p = phrase.strip()
    if not clean_p:
        return
    is_ru = bool(re.search(r"[а-яё]", clean_p.casefold()))
    sl, tl = ("ru", "en") if is_ru else ("en", "ru")
    try:
        u = f"https://googleapis.com{sl}&tl={tl}&dt=t&q={urllib.parse.quote(clean_p)}"
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8", errors="ignore"))
            tr = "".join(part[0] for part in data[0] if part and part[0])
            log_cb(f"ПЕРЕВОДЧИК [{sl.upper()}->{tl.upper()}]", tr, "69F0AE")
            speak_cb(tr)
            return
    except Exception:
        pass
    ans = ask_harvard_ai(f"Переведи точно на {'английский' if is_ru else 'русский'} язык и напиши только перевод: {clean_p}")
    log_cb("ПЕРЕВОДЧИК [AI]", ans, "69F0AE")
    speak_cb(ans)

def ocr_photo_and_solve(img_path, log_cb, speak_cb):
    log_cb("ФОТО-РЕШАТЕЛЬ", "Анализирую снимок теста и распознаю текст...", "00E5FF")
    speak_cb("Сканирую снимок теста, сэр.")
    try:
        with open(img_path, "rb") as f:
            b64_img = base64.b64encode(f.read()).decode("ascii")
        boundary = "----JarvisOCRBoundary7MA4YWxkTrZu0gW"
        body = (
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"apikey\"\r\n\r\nhelloworld\r\n"
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"language\"\r\n\r\nrus\r\n"
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"base64Image\"\r\n\r\ndata:image/jpeg;base64,{b64_img}\r\n"
            f"--{boundary}--\r\n"
        ).encode("utf-8")
        req = urllib.request.Request("https://ocr.space", data=body, headers={"Content-Type": f"multipart/form-data; boundary={boundary}", "User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            res = json.loads(resp.read().decode("utf-8", errors="ignore"))
            parsed = res.get("ParsedResults", [{}])[0].get("ParsedText", "").strip()
            if parsed:
                log_cb("OCR ТЕКСТ С ФОТО", parsed, "FFD54F")
                sol = solve_test_grade_5(parsed)
                log_cb("J.A.R.V.I.S. [РЕШЕНИЕ НА 5]", sol, "00E5FF")
                speak_cb(sol)
                return
    except Exception as e:
        log_cb("ФОТО-РЕШАТЕЛЬ", f"OCR-шлюз недоступен ({e}). Введите или продиктуйте текст задания.", "FF8A65")


QWEN_GGUF_URL = "https://huggingface.co"
QWEN_GGUF_PATH = os.path.join(storage_dir(), "qwen2.5-3b-instruct-q4_k_m.gguf")
LLAMA_BIN_URL = "https://github.com"
DOWNLOADING_QWEN = False

def download_qwen_3b_thread(log_cb, speak_cb):
    global DOWNLOADING_QWEN
    if DOWNLOADING_QWEN:
        log_cb("QWEN 2.5 3B", "Загрузка модели уже выполняется, сэр.", "FFD54F")
        return
    if os.path.exists(QWEN_GGUF_PATH) and os.path.getsize(QWEN_GGUF_PATH) > 1500000000:
        log_cb("QWEN 2.5 3B", f"Локальная модель Qwen 2.5 3B (1.93 ГБ) уже установлена в памяти: {QWEN_GGUF_PATH}", "69F0AE")
        speak_cb("Локальная модель Квен два и пять на три миллиарда параметров уже готова к работе, сэр.")
        return

    DOWNLOADING_QWEN = True
    log_cb("QWEN 2.5 3B", "Начинаю загрузку локальной нейросети Qwen 2.5 3B (1.93 ГБ) в память телефона...", "00E5FF")
    speak_cb("Запускаю скачивание локальной нейросети Квен два и пять на три миллиарда параметров, сэр.")
    try:
        existing = os.path.getsize(QWEN_GGUF_PATH) if os.path.exists(QWEN_GGUF_PATH) else 0
        req = urllib.request.Request(QWEN_GGUF_URL, headers={"User-Agent": "Mozilla/5.0"})
        if existing > 0:
            req.add_header("Range", f"bytes={existing}-")
        with urllib.request.urlopen(req, timeout=30) as resp:
            total = int(resp.headers.get("Content-Length", 1930000000)) + existing
            mode = "ab" if existing > 0 else "wb"
            done = existing
            last_pct = -1
            with open(QWEN_GGUF_PATH, mode) as f:
                while True:
                    chunk = resp.read(1024 * 512)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    pct = int((done / float(max(1, total))) * 100)
                    if pct >= last_pct + 5:
                        last_pct = pct
                        log_cb("QWEN 2.5 3B", f"Скачивание Qwen 2.5 3B: {pct}% ({done // (1024*1024)} / {total // (1024*1024)} МБ)", "4FC3F7")
        log_cb("QWEN 2.5 3B", "Загрузка Qwen 2.5 3B завершена на 100%! Модель готова к автономной работе.", "69F0AE")
        speak_cb("Загрузка нейросети Квен два и пять завершена, сэр.")
    except Exception as e:
        log_cb("QWEN 2.5 3B", f"Пауза загрузки ({e}). Нажмите МОЗГ 3B снова для докачки с места обрыва.", "FF8A65")
    finally:
        DOWNLOADING_QWEN = False

def solve_test_grade_5(query_text):
    kb_ctx = local_harvard_search(query_text) or ""
    exam_prompt = (
        "Ты — академический эксперт уровня Гарварда и председатель предметной комиссии ЕГЭ. "
        "Реши этот тест/задание строго на оценку «5» (100 баллов). "
        "Обязательно: 1) Проанализируй условие и исключи ловушки; 2) Сверь факты со справочником; "
        "3) Выведи чёткий ПРАВИЛЬНЫЙ ОТВЕТ и краткое обоснование на русском языке.\n\n"
        f"СПРАВОЧНИК: {kb_ctx}\n\nЗАДАНИЕ:\n{query_text}"
    )
    return ask_harvard_ai(exam_prompt)


EXAM_BANK = [
    ("Год Крещения Руси князем Владимиром?", "988"),
    ("Год Куликовской битвы?", "1380"),
    ("Год отмены крепостного права в России?", "1861"),
    ("Кто в РФ объявляет амнистию?", "Государственная Дума"),
    ("Кто в РФ решает вопросы помилования?", "Президент"),
    ("Сколько молекул АТФ образуется при полном окислении 1 молекулы глюкозы?", "38"),
    ("Чему равен предел sin(x)/x при x стремящемся к нулю?", "1"),
    ("Какой налог является региональным: НДС, транспортный или земельный?", "транспортный")
]

def has_internet():
    try:
        s = urllib.request.urlopen("http://google.com", timeout=2)
        s.close()
        return True
    except Exception:
        return False

OFFLINE_DOOM_HTML = """<!DOCTYPE html>
<html><head><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no">
<style>
body{margin:0;background:#000;overflow:hidden;touch-action:none;font-family:monospace;color:#0f0}
canvas{display:block;width:100vw;height:100vh}
#hud{position:fixed;top:8px;left:10px;font-size:16px;font-weight:bold;text-shadow:1px 1px #000}
.btn{position:fixed;bottom:18px;width:62px;height:62px;border-radius:50%;background:rgba(255,255,255,0.18);border:2px solid #0ff;color:#fff;font-size:20px;display:flex;align-items:center;justify-content:center;user-select:none}
#bL{left:14px;bottom:52px}#bR{left:142px;bottom:52px}#bF{left:78px;bottom:108px}#bB{left:78px;bottom:12px}
#bFire{right:20px;bottom:36px;width:82px;height:82px;border-color:#f33;background:rgba(255,40,40,0.35);font-size:16px;font-weight:bold}
</style></head><body>
<div id="hud">DOOM OFFLINE | KILLS: <span id="k">0</span> | HP: 100%</div>
<canvas id="c"></canvas>
<div class="btn" id="bF">▲</div><div class="btn" id="bB">▼</div>
<div class="btn" id="bL">◀</div><div class="btn" id="bR">▶</div>
<div class="btn" id="bFire">ОГОНЬ</div>
<script>
const c=document.getElementById('c'),ctx=c.getContext('2d');
function resize(){c.width=innerWidth;c.height=innerHeight}resize();onresize=resize;
const map=[
"1111111111111111",
"1000001000000001",
"1011101011110101",
"1010000000010101",
"1010111111010001",
"1000100000000101",
"1011101110111101",
"1000000010000001",
"1111111111111111"];
let px=1.5,py=1.5,pa=0,kills=0,flash=0;
let enemies=[{x:4.5,y:1.5,hp:2},{x:8.5,y:3.5,hp:2},{x:12.5,y:5.5,hp:2},{x:5.5,y:7.5,hp:2},{x:13.5,y:1.5,hp:2}];
const keys={};
function bind(id,k){const el=document.getElementById(id);el.ontouchstart=e=>{e.preventDefault();keys[k]=1};el.ontouchend=e=>{e.preventDefault();keys[k]=0};el.onmousedown=()=>keys[k]=1;el.onmouseup=()=>keys[k]=0}
bind('bF','F');bind('bB','B');bind('bL','L');bind('bR','R');
function shoot(){flash=5;for(let e of enemies){let dx=e.x-px,dy=e.y-py,d=Math.hypot(dx,dy),a=Math.atan2(dy,dx)-pa;while(a>Math.PI)a-=2*Math.PI;while(a<-Math.PI)a+=2*Math.PI;if(Math.abs(a)<0.22&&d<9){e.hp--;if(e.hp<=0){kills++;document.getElementById('k').innerText=kills;const sp=[[13.5,1.5],[1.5,7.5],[13.5,7.5],[7.5,3.5],[3.5,5.5]];const p=sp[Math.floor(Math.random()*sp.length)];e.x=p[0];e.y=p[1];e.hp=2}break}}}
document.getElementById('bFire').ontouchstart=e=>{e.preventDefault();shoot()};
document.getElementById('bFire').onmousedown=shoot;
function walk(nx,ny){return map[Math.floor(ny)]&&map[Math.floor(ny)][Math.floor(nx)]==='0'}
function loop(){
if(keys.L)pa-=0.05;if(keys.R)pa+=0.05;
if(keys.F){let nx=px+Math.cos(pa)*0.07,ny=py+Math.sin(pa)*0.07;if(walk(nx,py))px=nx;if(walk(px,ny))py=ny}
if(keys.B){let nx=px-Math.cos(pa)*0.07,ny=py-Math.sin(pa)*0.07;if(walk(nx,py))px=nx;if(walk(px,ny))py=ny}
const w=c.width,h=c.height;
ctx.fillStyle='#1a0b0e';ctx.fillRect(0,0,w,h/2);
ctx.fillStyle='#222';ctx.fillRect(0,h/2,w,h/2);
const rays=120,fov=Math.PI/3,rw=w/rays,zbuf=new Array(rays);
for(let i=0;i<rays;i++){
let ra=pa-fov/2+(i/rays)*fov,rc=Math.cos(ra),rs=Math.sin(ra),d=0.05;
while(d<15){d+=0.06;let tx=Math.floor(px+rc*d),ty=Math.floor(py+rs*d);if(!map[ty]||map[ty][tx]==='1')break}
let cd=d*Math.cos(ra-pa);zbuf[i]=cd;
let wh=Math.min(h,h/cd),sh=Math.max(25,Math.min(220,Math.floor(230-cd*16)));
ctx.fillStyle=`rgb(${sh},${Math.floor(sh*0.18)},${Math.floor(sh*0.18)})`;
ctx.fillRect(i*rw,(h-wh)/2,rw+1,wh);
}
enemies.sort((a,b)=>Math.hypot(b.x-px,b.y-py)-Math.hypot(a.x-px,a.y-py));
for(let e of enemies){
let dx=e.x-px,dy=e.y-py,dist=Math.hypot(dx,dy),a=Math.atan2(dy,dx)-pa;
while(a>Math.PI)a-=2*Math.PI;while(a<-Math.PI)a+=2*Math.PI;
if(Math.abs(a)<fov*0.7&&dist>0.3){
let sx=(0.5+a/fov)*w,eh=Math.min(h*0.9,h/dist),ew=eh*0.55,ri=Math.floor((sx/w)*rays);
if(ri>=0&&ri<rays&&dist<zbuf[ri]){
ctx.fillStyle=e.hp===2?'#2ecc71':'#f39c12';
ctx.fillRect(sx-ew/2,(h-eh)/2,ew,eh);
ctx.fillStyle='#000';ctx.fillRect(sx-ew*0.25,(h-eh)/2+eh*0.2,ew*0.15,eh*0.1);ctx.fillRect(sx+ew*0.1,(h-eh)/2+eh*0.2,ew*0.15,eh*0.1);
}}}
ctx.strokeStyle='#0ff';ctx.lineWidth=2;ctx.beginPath();ctx.arc(w/2,h/2,12,0,7);ctx.stroke();
if(flash>0){flash--;ctx.fillStyle='rgba(255,220,50,0.85)';ctx.beginPath();ctx.arc(w/2,h*0.78,34,0,7);ctx.fill()}
requestAnimationFrame(loop);
}loop();
</script></body></html>"""

def play_mp3_android(mp3_path):
    if not IS_ANDROID:
        return False
    try:
        MediaPlayer = autoclass("android.media.MediaPlayer")
        mp = MediaPlayer()
        mp.setDataSource(mp3_path)
        mp.prepare()
        mp.start()
        while mp.isPlaying():
            time.sleep(0.08)
        mp.release()
        return True
    except Exception:
        return False

def synth_neural_mp3(clean_text, out_mp3):
    txt = clean_text[:350]
    # 1. Нейросетевой русский мужской голос (Filipp / Dmitry) без акцента через чистый HTTP
    try:
        data_post = urllib.parse.urlencode({"msg": txt, "lang": "Filipp", "source": "ttsmp3"}).encode("utf-8")
        req1 = urllib.request.Request("https://ttsmp3.com", data=data_post, headers={"User-Agent": "Mozilla/5.0", "Content-Type": "application/x-www-form-urlencoded"})
        with urllib.request.urlopen(req1, timeout=8) as r1:
            info = json.loads(r1.read().decode("utf-8", errors="ignore"))
            mp3_url = info.get("URL", "")
            if mp3_url:
                with urllib.request.urlopen(urllib.request.Request(mp3_url, headers={"User-Agent": "Mozilla/5.0"}), timeout=8) as r2:
                    audio = r2.read()
                    if len(audio) > 500:
                        with open(out_mp3, "wb") as f:
                            f.write(audio)
                        return True
    except Exception as e:
        print("TTSMP3 Filipp err:", e)
    return False

def init_android_tts():
    global ANDROID_TTS
    if not IS_ANDROID:
        return
    try:
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
        Locale = autoclass("java.util.Locale")
        tts = TextToSpeech(PythonActivity.mActivity, None, "com.google.android.tts")
        time.sleep(0.6)
        ru_loc = Locale("ru", "RU")
        tts.setLanguage(ru_loc)
        try:
            best_v = None
            for v in tts.getVoices().toArray():
                vloc = str(v.getLocale()).lower()
                vn = str(v.getName()).lower()
                if "ru" in vloc or "ru-ru" in vn:
                    best_v = v
                    if any(t in vn for t in ("rud", "rue", "male", "man")):
                        break
            if best_v is not None:
                tts.setVoice(best_v)
        except Exception:
            pass
        tts.setPitch(0.62)
        tts.setSpeechRate(0.92)
        ANDROID_TTS = tts
    except Exception as e:
        print("Android TTS init err:", e)


def speak(text):
    global IS_SPEAKING
    clean = re.sub(r"\[/?[^\]]+\]", "", str(text)).strip()
    if not clean:
        return
    def _run():
        global IS_SPEAKING
        IS_SPEAKING = True
        try:
            mp3_file = os.path.join(storage_dir(), "jarvis_speech.mp3")
            if has_internet() and synth_neural_mp3(clean, mp3_file) and play_mp3_android(mp3_file):
                return
            if IS_ANDROID:
                if ANDROID_TTS is None:
                    init_android_tts()
                if ANDROID_TTS is not None:
                    HashMap = autoclass("java.util.HashMap")
                    ANDROID_TTS.speak(clean[:450], 0, HashMap())
        except Exception:
            pass
        finally:
            IS_SPEAKING = False
    threading.Thread(target=_run, daemon=True).start()

def local_harvard_search(query):
    ql = query.casefold()
    for subj, text in HARVARD_AND_SCHOOL_KB.items():
        if subj[:5] in ql:
            return text
    stops = ("какой", "какая", "когда", "что", "такое", "скажи", "напиши", "помоги", "реши", "объясни")
    words = [w for w in re.findall(r"[а-яёa-z]{4,}", ql) if w not in stops]
    if words:
        for text in HARVARD_AND_SCHOOL_KB.values():
            for chunk in re.split(r"[.;]", text):
                if any(w in chunk.casefold() for w in words):
                    return f"Из академической базы J.A.R.V.I.S.: {chunk.strip()}."
    return None

def ask_harvard_ai(user_text):
    kb_ctx = local_harvard_search(user_text)
    sys_prompt = {
        "role": "system",
        "content": (
            "Ты — J.A.R.V.I.S., тактический ИИ с интеллектом лучшего выпускника Гарварда и МГУ. "
            "Обращайся к пользователю «сэр». Отвечай глубоко, точно, структурированно и без воды на русском языке. "
            "Если задача научная или экзаменационная — рассуждай пошагово и дай точный итог."
        )
    }
    enriched_q = f"{user_text}\n\n[Академический справочник: {kb_ctx}]" if kb_ctx else user_text
    messages = [sys_prompt] + list(CHAT_HISTORY) + [{"role": "user", "content": enriched_q}]

    # 1. Локальная Qwen 2.5 3B прямо на телефоне (Termux / Ollama 127.0.0.1:11434)
    try:
        q_payload = json.dumps({"model": "qwen2.5:3b", "messages": messages, "stream": False}).encode("utf-8")
        q_req = urllib.request.Request("http://127.0.0", data=q_payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(q_req, timeout=25) as q_resp:
            q_txt = json.loads(q_resp.read().decode("utf-8", errors="ignore")).get("message", {}).get("content", "").strip()
            if q_txt:
                CHAT_HISTORY.append({"role": "user", "content": user_text})
                CHAT_HISTORY.append({"role": "assistant", "content": q_txt})
                return q_txt.replace("**", "").strip()
    except Exception:
        pass

    # 2. Облачный шлюз (только если есть интернет)
    if has_internet():
        if has_internet():
            for mdl in ("qwen", "openai"):
                try:
                    payload = json.dumps({"model": mdl, "messages": messages, "seed": 42}).encode("utf-8")
                    req = urllib.request.Request("https://pollinations.ai", data=payload, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
                    with urllib.request.urlopen(req, timeout=10) as resp:
                        raw = resp.read().decode("utf-8", errors="ignore").strip()
                        txt = json.loads(raw).get("choices", [{}])[0].get("message", {}).get("content", "").strip() if raw.startswith("{") else raw
                        if txt and "<html" not in txt.lower():
                            CHAT_HISTORY.append({"role": "user", "content": user_text})
                            CHAT_HISTORY.append({"role": "assistant", "content": txt})
                            return txt.replace("**", "").strip()
                except Exception:
                    pass

    return kb_ctx if kb_ctx else "Сэр, локальная Qwen 2.5 3B (127.0.0.1:11434) не запущена, а сеть недоступна. Встроенная академическая база (Гарвард + ЕГЭ 9–11 кл.), сейф и DOOM 1993 активны."
def get_telemetry():
    if not IS_ANDROID:
        return "ПК-режим: заряд 100%, темп. 36.6°C, ОЗУ в норме."
    parts = []
    try:
        with open("/sys/class/power_supply/battery/capacity") as f:
            parts.append(f"Заряд: {f.read().strip()}%")
    except Exception:
        pass
    try:
        with open("/sys/class/power_supply/battery/temp") as f:
            parts.append(f"Темп. батареи: {int(f.read().strip()) / 10.0:.1f}°C")
    except Exception:
        pass
    try:
        mem = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                mem[k.strip()] = int(v.strip().split())
        parts.append(f"Свободно ОЗУ: {mem.get('MemAvailable', 0) // 1024}/{mem.get('MemTotal', 0) // 1024} МБ")
    except Exception:
        pass
    try:
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Context = autoclass("android.content.Context")
        wm = cast("android.net.wifi.WifiManager", PythonActivity.mActivity.getApplicationContext().getSystemService(Context.WIFI_SERVICE))
        rssi = wm.getConnectionInfo().getRssi()
        parts.append(f"Wi-Fi: {rssi} dBm" if rssi > -120 else "Wi-Fi: отключён")
    except Exception:
        pass
    return " | ".join(parts) + "." if parts else "Системные датчики в норме."

def fetch_weather_and_gps():
    lat, lon, note = 55.6743, 37.8582, "Локация: г. Котельники, МО (55.6743, 37.8582)"
    if IS_ANDROID:
        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Context = autoclass("android.content.Context")
            LocationManager = autoclass("android.location.LocationManager")
            lm = cast("android.location.LocationManager", PythonActivity.mActivity.getSystemService(Context.LOCATION_SERVICE))
            for prov in (LocationManager.GPS_PROVIDER, LocationManager.NETWORK_PROVIDER, LocationManager.PASSIVE_PROVIDER):
                try:
                    loc = lm.getLastKnownLocation(prov)
                    if loc is not None:
                        lat, lon = round(loc.getLatitude(), 4), round(loc.getLongitude(), 4)
                        note = f"Спутник GPS ({prov}): {lat}, {lon}"
                        break
                except Exception:
                    continue
        except Exception:
            pass
    if not has_internet():
        return f"{note} | Автономный режим (офлайн-карты Москвы и МО активны)."
    try:
        url = f"https://open-meteo.com{lat}&longitude={lon}&current_weather=true"
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=6) as resp:
            cw = json.loads(resp.read().decode("utf-8")).get("current_weather", {})
            return f"{note} | Погода: {cw.get('temperature', '?')}°C, ветер: {cw.get('windspeed', '?')} км/ч."
    except Exception:
        return f"{note} | Автономный GPS-режим."

def android_hw(action_type, param=""):
    if not IS_ANDROID:
        return False
    try:
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        Context = autoclass("android.content.Context")
        act = PythonActivity.mActivity
        if action_type == "call":
            act.startActivity(Intent(Intent.ACTION_DIAL, Uri.parse(f"tel:{param}")))
        elif action_type == "whatsapp":
            num = re.sub(r"\D", "", param)
            act.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(f"https://wa.me{num}" if num else "https://wa.me")))
        elif action_type == "torch":
            cm = cast("android.hardware.camera2.CameraManager", act.getSystemService(Context.CAMERA_SERVICE))
            cm.setTorchMode(cm.getCameraIdList()[0], param == "on")
        elif action_type == "alarm":
            AlarmClock = autoclass("android.provider.AlarmClock")
            hh, mm = map(int, param.split(":"))
            it = Intent(AlarmClock.ACTION_SET_ALARM)
            it.putExtra(AlarmClock.EXTRA_HOUR, hh)
            it.putExtra(AlarmClock.EXTRA_MINUTES, mm)
            act.startActivity(it)
        elif action_type == "combat":
            AudioManager = autoclass("android.media.AudioManager")
            cast("android.media.AudioManager", act.getSystemService(Context.AUDIO_SERVICE)).setRingerMode(AudioManager.RINGER_MODE_SILENT)
            lp = act.getWindow().getAttributes()
            lp.screenBrightness = 0.45
            act.getWindow().setAttributes(lp)
        return True
    except Exception:
        return False

class ArcReactorWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.angle = 0
        Clock.schedule_interval(self.update_anim, 1.0 / 16.0)

    def update_anim(self, dt):
        self.canvas.clear()
        cx, cy = self.center_x, self.center_y
        r = min(self.width, self.height) * 0.36
        col = (1.0, 0.25, 0.15, 1) if IS_SPEAKING else (0.0, 0.88, 1.0, 1)
        with self.canvas:
            Color(*col)
            Line(circle=(cx, cy, r), width=2)
            Line(circle=(cx, cy, r * 0.72, self.angle, self.angle + 110), width=2.8)
            Line(circle=(cx, cy, r * 0.72, self.angle + 180, self.angle + 290), width=2.8)
            Ellipse(pos=(cx - r * 0.3, cy - r * 0.3), size=(r * 0.6, r * 0.6))
        self.angle = (self.angle + (14 if IS_SPEAKING else 4)) % 360
class JarvisMobileApp(App):
    def build(self):
        Window.clearcolor = (0.02, 0.04, 0.08, 1)
        self.last_reply = ""
        if IS_ANDROID:
            try:
                request_permissions([
                    Permission.RECORD_AUDIO, Permission.CAMERA,
                    Permission.READ_EXTERNAL_STORAGE, Permission.WRITE_EXTERNAL_STORAGE,
                    Permission.CALL_PHONE, Permission.ACCESS_FINE_LOCATION, Permission.ACCESS_COARSE_LOCATION
                ])
            except Exception:
                pass

        root = BoxLayout(orientation="vertical", padding=8, spacing=6)

        self.stealth_mode = False
        top_bar = BoxLayout(size_hint_y=None, height=46, spacing=6)
        top_bar.add_widget(Button(text="☰ МЕНЮ ПРОГРАММ", font_size="14sp", bold=True, background_color=(0.0, 0.55, 0.85, 1), on_press=self.open_catalog_menu))
        top_bar.add_widget(Button(text="DOOM 1993", font_size="13sp", bold=True, size_hint_x=0.38, background_color=(0.82, 0.15, 0.25, 1), on_press=self.open_doom))
        top_bar.add_widget(Button(text="СТЕЛС", font_size="13sp", size_hint_x=0.28, background_color=(0.15, 0.15, 0.18, 1), on_press=self.toggle_stealth))
        root.add_widget(top_bar)

        root.add_widget(ArcReactorWidget(size_hint_y=None, height=100))

        self.scroll = ScrollView()
        self.chat_lbl = Label(text="", size_hint_y=None, markup=True, color=(0.90, 0.98, 1.0, 1), halign="left", valign="top", font_size="17sp")
        self.chat_lbl.bind(width=lambda inst, val: setattr(inst, "text_size", (val - 16, None)))
        self.chat_lbl.bind(texture_size=lambda inst, val: setattr(inst, "height", val[1]))
        self.scroll.add_widget(self.chat_lbl)
        root.add_widget(self.scroll)

        bot = BoxLayout(size_hint_y=None, height=52, spacing=5)
        bot.add_widget(Button(text="ГОЛОС", size_hint_x=None, width=70, background_color=(0.0, 0.55, 0.85, 1), on_press=self.listen_voice))
        self.inp = TextInput(hint_text="Вопрос (Гарвард/ЕГЭ) или команда...", multiline=False, background_color=(0.06, 0.1, 0.16, 1), foreground_color=(1, 1, 1, 1))
        self.inp.bind(on_text_validate=self.on_send)
        bot.add_widget(self.inp)
        bot.add_widget(Button(text=">", size_hint_x=None, width=52, background_color=(0.0, 0.85, 1, 1), on_press=self.on_send))
        bot.add_widget(Button(text="КОПИЯ", size_hint_x=None, width=66, background_color=(0.25, 0.35, 0.45, 1), on_press=self.copy_last))
        root.add_widget(bot)

        install_antibug(self)
        threading.Thread(target=init_android_tts, daemon=True).start()
        Clock.schedule_once(lambda dt: self.boot_seq(), 0.25)
        return root

    @mainthread
    def add_log(self, who, text, hex_col="00E5FF"):
        safe_txt = escape_markup(str(text))
        self.chat_lbl.text += f"\n[b][color={hex_col}]{who}:[/color][/b] {safe_txt}\n"
        self.last_reply = str(text)
        Clock.schedule_once(lambda dt: setattr(self.scroll, "scroll_y", 0), 0.05)
        Clock.schedule_once(lambda dt: setattr(self.scroll, "scroll_y", 0), 0.20)

    def copy_last(self, *args):
        if self.last_reply:
            Clipboard.copy(self.last_reply)
            self.add_log("СИСТЕМА", "Последний ответ скопирован в буфер обмена, сэр.", "FFD54F")

    def boot_seq(self):
        has_3b = os.path.exists(QWEN_GGUF_PATH) and os.path.getsize(QWEN_GGUF_PATH) > 1500000000
        status_3b = "Локальная Qwen 2.5 3B активна." if has_3b else "Нажмите кнопку МОЗГ 3B для скачивания локальной Qwen 2.5 3B (1.93 ГБ)."
        msg = f"Системы J.A.R.V.I.S. активированы, сэр. Режим отличника на 5 включён. {status_3b}"
        self.add_log("J.A.R.V.I.S.", msg, "00E5FF")
        speak(msg)

    def clean_ram(self, *args):
        gc.collect()
        if IS_ANDROID:
            try:
                autoclass("java.lang.System").gc()
            except Exception:
                pass
        msg = "Оперативная память оптимизирована, сэр."
        self.add_log("J.A.R.V.I.S. [ОЗУ]", msg, "FFD54F")
        speak(msg)

    def show_telemetry(self, *args):
        msg = get_telemetry()
        self.add_log("J.A.R.V.I.S. [ТЕЛЕМЕТРИЯ]", msg, "4FC3F7")
        speak(msg)

    def show_radar(self, *args):
        self.add_log("J.A.R.V.I.S. [РАДАР]", "Сканирование GPS и метеосводки...", "4DB6AC")
        def _w():
            res = fetch_weather_and_gps()
            self.add_log("J.A.R.V.I.S. [РАДАР]", res, "4DB6AC")
            speak(res)
        threading.Thread(target=_w, daemon=True).start()
    def toggle_spy_rec(self, *args):
        global RECORDER, IS_RECORDING
        if not IS_ANDROID:
            self.add_log("ДИКТОФОН", "Доступно только на Android.", "FF8A65")
            return
        try:
            MediaRecorder = autoclass("android.media.MediaRecorder")
            if not IS_RECORDING:
                out_file = os.path.join(storage_dir(), f"rec_{int(time.time())}.3gp")
                rec = MediaRecorder()
                rec.setAudioSource(1)
                rec.setOutputFormat(1)
                rec.setAudioEncoder(1)
                rec.setOutputFile(out_file)
                rec.prepare()
                rec.start()
                RECORDER = rec
                IS_RECORDING = True
                self.add_log("ДИКТОФОН", f"Скрытая запись запущена: {os.path.basename(out_file)}", "FF8A65")
                speak("Скрытая запись активирована, сэр.")
            else:
                RECORDER.stop()
                RECORDER.release()
                RECORDER = None
                IS_RECORDING = False
                self.add_log("ДИКТОФОН", "Запись сохранена в память устройства.", "FF8A65")
                speak("Запись завершена.")
        except Exception as e:
            IS_RECORDING = False
            self.add_log("ДИКТОФОН", f"Ошибка микрофона: {e}", "FF5252")

    def open_vault(self, *args):
        box = BoxLayout(orientation="vertical", padding=8, spacing=6)
        pwd_in = TextInput(hint_text="Мастер-пароль", password=True, multiline=False, size_hint_y=None, height=44)
        secret_in = TextInput(hint_text="Секретные данные...", multiline=True)
        status = Label(text="SHA-256 Крипто-сейф", size_hint_y=None, height=28)
        box.add_widget(pwd_in)
        box.add_widget(secret_in)
        box.add_widget(status)
        pop = Popup(title="КРИПТО-СЕЙФ J.A.R.V.I.S.", content=box, size_hint=(0.92, 0.65))

        def _crypt(data_b, p):
            key = hashlib.sha256(p.encode("utf-8")).digest()
            return bytes([b ^ key[i % len(key)] for i, b in enumerate(data_b)])

        def _save(*a):
            p = pwd_in.text.strip()
            if not p: return
            with open(VAULT_FILE, "wb") as f:
                f.write(base64.b64encode(_crypt(secret_in.text.encode("utf-8"), p)))
            status.text = "Зашифровано."
            speak("Данные зашифрованы в сейфе, сэр.")

        def _load(*a):
            p = pwd_in.text.strip()
            if not p or not os.path.exists(VAULT_FILE): return
            with open(VAULT_FILE, "rb") as f:
                secret_in.text = _crypt(base64.b64decode(f.read()), p).decode("utf-8", errors="replace")
            status.text = "Расшифровано."
            speak("Доступ к сейфу разрешён.")

        btns = BoxLayout(size_hint_y=None, height=44, spacing=6)
        btns.add_widget(Button(text="ОТКРЫТЬ", on_press=_load))
        btns.add_widget(Button(text="ЗАШИФРОВАТЬ", on_press=_save))
        btns.add_widget(Button(text="ЗАКРЫТЬ", on_press=pop.dismiss))
        box.add_widget(btns)
        pop.open()

    def open_contacts(self, *args):
        box = BoxLayout(orientation="vertical", padding=8, spacing=6)
        try:
            with open(CONTACTS_FILE, encoding="utf-8") as f: c_data = json.load(f)
        except Exception:
            c_data = DEFAULT_CONTACTS
        ti = TextInput(text="\n".join(f"{k}:{v}" for k, v in c_data.items()), multiline=True)
        box.add_widget(ti)
        pop = Popup(title="КОНТАКТЫ (имя:номер)", content=box, size_hint=(0.9, 0.6))
        def _save(*a):
            nc = {l.split(":", 1)[0].strip().lower(): l.split(":", 1)[1].strip() for l in ti.text.splitlines() if ":" in l}
            with open(CONTACTS_FILE, "w", encoding="utf-8") as f: json.dump(nc, f, ensure_ascii=False)
            pop.dismiss()
        box.add_widget(Button(text="СОХРАНИТЬ", size_hint_y=None, height=44, on_press=_save))
        pop.open()

    def open_cam(self, *args):
        if not IS_ANDROID: return
        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            MediaStore = autoclass("android.provider.MediaStore")
            StrictMode = autoclass("android.os.StrictMode")
            Builder = autoclass("android.os.StrictMode$VmPolicy$Builder")
            StrictMode.setVmPolicy(Builder().build())
            PythonActivity.mActivity.startActivity(Intent(MediaStore.ACTION_IMAGE_CAPTURE))
            self.add_log("КАМЕРА", "Оптический сенсор активирован.", "69F0AE")
        except Exception as e:
            self.add_log("КАМЕРА", f"Ошибка: {e}", "FF5252")

    def listen_voice(self, *args):
        if not IS_ANDROID: return
        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            RecognizerIntent = autoclass("android.speech.RecognizerIntent")
            it = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            it.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            it.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "ru-RU")
            PythonActivity.mActivity.startActivityForResult(it, 1001)
        except Exception as e:
            self.add_log("ГОЛОС", f"Ошибка: {e}", "FF5252")

    def open_doom(self, *args):
        if not IS_ANDROID:
            webbrowser.open("https://dos.zone")
            return
        try:
            from android.runnable import run_on_ui_thread

            @run_on_ui_thread
            def _launch_original_doom():
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                WebView = autoclass("android.webkit.WebView")
                WebViewClient = autoclass("android.webkit.WebViewClient")
                LinearLayout = autoclass("android.widget.LinearLayout")
                ButtonAndroid = autoclass("android.widget.Button")
                ViewGroupLayoutParams = autoclass("android.view.ViewGroup$LayoutParams")

                act = PythonActivity.mActivity
                layout = LinearLayout(act)
                layout.setOrientation(1)

                close_btn = ButtonAndroid(act)
                close_btn.setText("← ВЕРНУТЬСЯ В J.A.R.V.I.S.")
                close_btn.setBackgroundColor(-12303292)
                close_btn.setTextColor(-1)

                wv = WebView(act)
                settings = wv.getSettings()
                settings.setJavaScriptEnabled(True)
                settings.setDomStorageEnabled(True)
                settings.setMediaPlaybackRequiresUserGesture(False)
                wv.setWebViewClient(WebViewClient())
                wv.loadUrl("https://dos.zone")

                layout.addView(close_btn, ViewGroupLayoutParams(-1, 110))
                layout.addView(wv, ViewGroupLayoutParams(-1, -1))
                act.addContentView(layout, ViewGroupLayoutParams(-1, -1))

                def _on_close(view):
                    wv.loadUrl("about:blank")
                    wv.destroy()
                    parent = layout.getParent()
                    if parent is not None:
                        parent.removeView(layout)

                close_btn.setOnClickListener(_on_close)

            _launch_original_doom()
            self.add_log("DOOM (1993)", "Запущен оригинальный DOOM E1M1 (Hangar) с сенсорным управлением.", "FF5252")
            speak("Запускаю оригинальный Дум, сэр.")
        except Exception as e:
            self.add_log("DOOM", f"Ошибка запуска: {e}", "FF5252")
    def open_catalog_menu(self, *args):
        from kivy.uix.gridlayout import GridLayout
        box = BoxLayout(orientation="vertical", padding=10, spacing=8)
        grid = GridLayout(cols=2, spacing=8)
        pop = Popup(title="КАТАЛОГ ПРОГРАММ J.A.R.V.I.S.", content=box, size_hint=(0.95, 0.82))

        def run_and_close(fn):
            def _h(*a):
                pop.dismiss()
                fn()
            return _h

        items = [
            ("СКАЧАТЬ МОЗГ 3B", (0.10, 0.55, 0.85, 1), lambda: threading.Thread(target=download_qwen_3b_thread, args=(self.add_log, speak), daemon=True).start()),
            ("ОРИГИНАЛ DOOM 1993", (0.82, 0.15, 0.25, 1), self.open_doom),
            ("ФОТО-РЕШАТЕЛЬ OCR", (0.0, 0.55, 0.45, 1), self.photo_ocr_solve),
            ("ТЕСТ ЕГЭ НА «5»", (0.75, 0.48, 0.10, 1), lambda: (setattr(self.inp, "text", "егэ тест"), self.on_send())),
            ("КРИПТО-СЕЙФ SHA-256", (0.55, 0.22, 0.75, 1), self.open_vault),
            ("ТЕЛЕМЕТРИЯ ДАТЧИКОВ", (0.15, 0.45, 0.65, 1), self.show_telemetry),
            ("РАДАР И ПОГОДА", (0.10, 0.60, 0.55, 1), self.show_radar),
            ("МАРШРУТ МОСКВА / МО", (0.18, 0.58, 0.35, 1), lambda: offline_route_msk("котельники", self.add_log, speak)),
            ("СКРЫТЫЙ ДИКТОФОН", (0.80, 0.28, 0.15, 1), self.toggle_spy_rec),
            ("КАМЕРА СМАРТФОНА", (0.0, 0.58, 0.38, 1), self.open_cam),
            ("КОНТАКТЫ И ЗВОНКИ", (0.65, 0.42, 0.12, 1), self.open_contacts),
            ("ОЧИСТКА ОЗУ", (0.70, 0.20, 0.20, 1), self.clean_ram),
        ]
        for title, col, action in items:
            grid.add_widget(Button(text=title, font_size="12sp", bold=True, background_color=col, on_press=run_and_close(action)))

        box.add_widget(grid)
        box.add_widget(Button(text="ЗАКРЫТЬ КАТАЛОГ", size_hint_y=None, height=44, background_color=(0.3, 0.3, 0.35, 1), on_press=pop.dismiss))
        pop.open()

    def toggle_stealth(self, *args):
        self.stealth_mode = not self.stealth_mode
        if self.stealth_mode:
            Window.clearcolor = (0.0, 0.0, 0.0, 1)
            self.chat_lbl.color = (0.28, 0.28, 0.28, 1)
            self.chat_lbl.font_size = "13sp"
            if IS_ANDROID:
                try:
                    PythonActivity = autoclass("org.kivy.android.PythonActivity")
                    Context = autoclass("android.content.Context")
                    AudioManager = autoclass("android.media.AudioManager")
                    am = cast("android.media.AudioManager", PythonActivity.mActivity.getSystemService(Context.AUDIO_SERVICE))
                    am.setStreamVolume(AudioManager.STREAM_MUSIC, 2, 0)
                    lp = PythonActivity.mActivity.getWindow().getAttributes()
                    lp.screenBrightness = 0.02
                    PythonActivity.mActivity.getWindow().setAttributes(lp)
                except Exception:
                    pass
            self.add_log("СТЕЛС", "Режим Невидимка (чёрный OLED + тихий звук) активен.", "333333")
        else:
            Window.clearcolor = (0.02, 0.04, 0.08, 1)
            self.chat_lbl.color = (0.90, 0.98, 1.0, 1)
            self.chat_lbl.font_size = "17sp"
            if IS_ANDROID:
                try:
                    PythonActivity = autoclass("org.kivy.android.PythonActivity")
                    lp = PythonActivity.mActivity.getWindow().getAttributes()
                    lp.screenBrightness = 0.75
                    PythonActivity.mActivity.getWindow().setAttributes(lp)
                except Exception:
                    pass
            self.add_log("СИСТЕМА", "Стандартный тактический режим восстановлен.", "00E5FF")

    def photo_ocr_solve(self, *args):
        self.open_cam()
        self.add_log("ФОТО-ТЕСТ", "Сделайте снимок теста. Если снимок уже есть в галерее — напишите «реши последнее фото» или вставьте текст.", "00E5FF")

    def quick_translate(self, *args):
        q = self.inp.text.strip()
        if q:
            self.inp.text = ""
            threading.Thread(target=translate_sync, args=(q, self.add_log, speak), daemon=True).start()
        else:
            self.add_log("ПЕРЕВОДЧИК", "Введите текст в поле снизу и нажмите ПЕРЕВОД (или напишите: переведи привет).", "69F0AE")

    def on_send(self, *args):
        global CURRENT_EXAM_ANSWER
        text = self.inp.text.strip()
        if not text: return
        self.inp.text = ""
        self.add_log("ВЫ", text, "69F0AE")
        low = text.casefold()

        if CURRENT_EXAM_ANSWER:
            exp = CURRENT_EXAM_ANSWER
            CURRENT_EXAM_ANSWER = False
            msg = f"Верно, сэр ({exp})." if exp.casefold() in low else f"Ошибка. Правильный ответ: {exp}."
            self.add_log("J.A.R.V.I.S. [ЭКЗАМЕН]", msg, "FFD54F")
            speak(msg)
            return

        if low.startswith("переведи "):
            threading.Thread(target=translate_sync, args=(text[9:], self.add_log, speak), daemon=True).start()
            return

        if low.startswith("маршрут ") or low.startswith("поехали "):
            dest = text.split(maxsplit=1)[1]
            offline_route_msk(dest, self.add_log, speak)
            return
        if low in ("привет", "здравствуй", "джарвис", "хай"):
            msg = "К вашим услугам, сэр. Локальная Qwen 2.5 3B и академические базы уровня Гарварда готовы."
            self.add_log("J.A.R.V.I.S.", msg, "00E5FF")
            speak(msg)
            return
        if any(w in low for w in ("время", "который час", "дата")):
            msg = f"Системное время: {time.strftime('%H:%M, дата: %d.%m.%Y')}, сэр."
            self.add_log("J.A.R.V.I.S.", msg, "00E5FF")
            speak(msg)
            return
        if low in ("егэ тест", "тест", "вопрос"):
            q, a = random.choice(EXAM_BANK)
            CURRENT_EXAM_ANSWER = a
            self.add_log("J.A.R.V.I.S. [ТЕСТ]", f"Вопрос: {q}", "FFD54F")
            speak(q)
            return
        if "фонарик вкл" in low:
            android_hw("torch", "on")
            self.add_log("СИСТЕМА", "Фонарик включён.", "FFD54F")
            return
        if "фонарик выкл" in low:
            android_hw("torch", "off")
            self.add_log("СИСТЕМА", "Фонарик выключен.", "FFD54F")
            return
        if low in ("режим бой", "бой", "тишина"):
            android_hw("combat")
            self.add_log("СИСТЕМА", "Боевой режим активирован (без звука, 45% яркости).", "FF5252")
            return
        if re.fullmatch(r"[\d\s\+\-\*\/\(\)\.]+", text):
            try:
                res = eval(text, {"__builtins__": None}, {})
                msg = f"Результат вычисления: {res}"
                self.add_log("РАСЧЁТ", msg, "69F0AE")
                speak(msg)
                return
            except Exception:
                pass

        def _ai():
            is_test = any(w in low for w in ("тест", "реши", "вариант", "егэ", "огэ", "задач", "выбери", "установи соответствие", "1)", "а)"))
            ans = solve_test_grade_5(text) if is_test else ask_harvard_ai(text)
            self.add_log("J.A.R.V.I.S.", ans, "00E5FF")
            speak(ans)
        threading.Thread(target=_ai, daemon=True).start()

if __name__ == "__main__":
    JarvisMobileApp().run()






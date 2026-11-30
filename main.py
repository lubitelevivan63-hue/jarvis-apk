import os, ssl, gc, re, time, json, random, hashlib, base64, threading, urllib.request, urllib.parse
from collections import deque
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

try:
    ssl._create_default_https_context = ssl._create_unverified_context
except Exception:
    pass
IS_ANDROID = ("ANDROID_ARGUMENT" in os.environ) or ("ANDROID_ROOT" in os.environ)
if IS_ANDROID:
    from jnius import autoclass, cast
    from android.permissions import check_permission, request_permissions, Permission
    from android.storage import app_storage_path

def storage_dir():
    return app_storage_path() if IS_ANDROID else os.path.dirname(os.path.abspath(__file__))

CONTACTS_FILE = os.path.join(storage_dir(), "contacts.json")
NOTES_FILE = os.path.join(storage_dir(), "notes.json")
VAULT_FILE = os.path.join(storage_dir(), "vault.dat")
DEFAULT_CONTACTS = {"мама": "+79000000001", "папа": "+79000000002", "брат": "+79000000003"}
def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default

def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)

def load_contacts():
    c = load_json(CONTACTS_FILE, None)
    return c if isinstance(c, dict) else DEFAULT_CONTACTS.copy()

def save_contacts(data):
    save_json(CONTACTS_FILE, data)

def load_notes():
    n = load_json(NOTES_FILE, [])
    return n if isinstance(n, list) else []

def save_notes(items):
    save_json(NOTES_FILE, items)

def normalize_answer(value):
    v = str(value).casefold().replace("ё", "е")
    words = [w for w in re.findall(r"\w+", v, flags=re.UNICODE) if w not in ("год", "года", "году")]
    return "".join(words)

def answer_matches(answer, expected):
    return bool(normalize_answer(answer)) and normalize_answer(answer) == normalize_answer(expected)

def find_contact_number(contacts, target):
    nt = normalize_answer(target)
    if not nt or not isinstance(contacts, dict):
        return None
    for name, num in contacts.items():
        nn = normalize_answer(name)
        if nn == nt or (len(nn) >= 3 and nn[:-1] in nt):
            return num
    return None
HIST_FACTS = (
    "БАЗА ИСТОРИИ РФ: 862 - призвание варягов; 882 - объединение Новгорода и Киева; 988 - Крещение Руси; "
    "1147 - первое упоминание Москвы; 1240 - Невская битва; 1242 - Ледовое побоище; "
    "1380 - Куликовская битва; 1480 - стояние на реке Угре; 1497 - Судебник Ивана III; 1547 - венчание Ивана IV на царство; "
    "1612 - освобождение Москвы Мининым и Пожарским; 1613 - избрание Михаила Романова; 1649 - Соборное уложение; "
    "1700-1721 - Северная война (1709 Полтава, 1721 Ништадтский мир); 1812 - Бородинская битва; 1825 - Декабристы; "
    "1861 - отмена крепостного права; 1917 - революция; 1922 - образование СССР; 1941-1945 - ВОВ (22.06.1941, 09.05.1945); "
    "12.04.1961 - полёт Гагарина; 1991 - распад СССР; 12.12.1993 - Конституция РФ."
)

SOC_FACTS = (
    "БАЗА ОБЩЕСТВОЗНАНИЯ РФ: Налоги: Федеральные (НДС, НДФЛ, налог на прибыль, акцизы, НДПИ, водный, госпошлина); "
    "Региональные (транспортный, на имущество организаций, на игорный бизнес); Местные (земельный, на имущество физлиц, торговый сбор). "
    "Полномочия: Президент (помилование, гражданство, военная доктрина); Госдума (амнистия, глава ЦБ, законы); "
    "Совет Федерации (границы регионов, импичмент, судьи КС и ВС); Правительство (федеральный бюджет, госсобственность). "
    "Доходы факторов: труд-зарплата, земля-рента, капитал-процент, предпринимательство-прибыль, информация-роялти."
)

FORMULAS_DB = {
    "матем": "[МАТЕМАТИКА]\n(a+b)^2 = a^2 + 2ab + b^2; a^2-b^2 = (a-b)(a+b); D = b^2-4ac; x1,2 = (-b +- sqrt(D))/2a\nsin^2(a) + cos^2(a) = 1; sin(2a) = 2sin(a)cos(a); (x^n)' = n*x^(n-1); (sin x)' = cos x; (e^x)' = e^x\nS_треуг = 1/2*a*h; S_круга = pi*R^2; V_шара = 4/3*pi*R^3",
    "физик": "[ФИЗИКА]\nv = v0 + a*t; S = v0*t + a*t^2/2; F = m*a; p = m*v; E_k = m*v^2/2; E_p = m*g*h\np*V = nu*R*T; U = c*m*dT; I = U/R; P = U*I = I^2*R; F_A = B*I*L*sin(a); E = h*nu",
    "химия": "[ХИМИЯ]\nn = m/M = V/V_m (V_m = 22.4 л/моль) = N/N_A (6.02*10^23); w = (m_в / m_р-ра)*100%\nАлканы: C_nH_(2n+2); Алкены: C_nH_2n; Алкины: C_nH_(2n-2); Арены: C_nH_(2n-6)"
}
TEXTBOOKS_9_11 = {

    "химия_9_11": (
        "[УЧЕБНИКИ ХИМИИ 9–11 КЛ. (Габриелян, Ерёмин, Рудзитис)]: "
        "Общая и неорганическая химия: электроотрицательность растёт к фтору (вправо и вверх по таблице Менделеева), металлические свойства и радиус атома растут влево и вниз. "
        "Типы кристаллической решётки: атомная (алмаз, графит, Si, SiO2, B — сверхтвёрдые, тугоплавкие), ионная (соли, щёлочи, основные оксиды — тугоплавкие, проводят ток в расплаве/растворе), молекулярная (газы, вода, лёд, органические вещества — летучие, низкая t_пл), металлическая. "
        "Гидролиз солей: соль сильного основания и слабой кислоты (Na2CO3) — среда щелочная (pH>7); соль слабого основания и сильной кислоты (CuSO4, NH4Cl) — среда кислая (pH<7); соль сильного основания и сильной кислоты (NaCl) — не гидролизуется (pH=7). "
        "Электролиз растворов на катоде: катионы активных металлов (от Li до Al) не восстанавливаются — выделяется H2; металлы средней активности (Zn..H) — выделяется и металл, и H2; малоактивные (после H: Cu, Ag, Au) — только металл. На аноде: бескислородные анионы (Cl-, Br-, I-, S2-) окисляются сами, кислородсодержащие (SO4^2-, NO3-, CO3^2-) и F- — выделяется O2 из воды. "
        "Органическая химия: правило Марковникова (при присоединении HX к несимметричным алкенам H идёт к более гидрированному углероду), реакция Кучерова (гидратация ацетилена -> уксусный альдегид, остальных алкинов -> кетоны), реакция Зинина (восстановление нитробензола -> анилин), качественные реакции: на алкены/алкины — обесцвечивание бромной воды и KMnO4; на альдегиды — реакция «серебряного зеркала» с [Ag(NH3)2]OH и Cu(OH)2 при нагревании (красный осадок Cu2O); на фенол — фиолетовое окрашивание с FeCl3; на крахмал — синее окрашивание с йодом."
    ),
    "биология_9_11": (
        "[УЧЕБНИКИ БИОЛОГИИ 9–11 КЛ. (Пасечник, Теремов, Петросова)]: "
        "Цитология и биохимия: органоиды клетки — двумембранные (ядро, митохондрии — синтез АТФ, пластиды: хлоропласты — фотосинтез), одномембранные (ЭПС, аппарат Гольджи — упаковка и секреция, лизосомы — расщепление, вакуоли), немембранные (рибосомы — синтез белка, клеточный центр — веретено деления, жгутики/реснички). "
        "Энергетический обмен: 1) подготовительный (в ЖКТ/лизосомах, рассеивается тепло); 2) гликолиз (в цитоплазме, бескислородный: 1 глюкоза -> 2 ПВК + 2 АТФ); 3) кислородное окисление (в митохондриях: 2 ПВК -> CO2 + H2O + 36 АТФ; всего 38 АТФ). "
        "Фотосинтез: световая фаза (на тилакоидах: фотолиз воды с выделением O2, синтез АТФ и НАДФ*Н2) и темновая фаза (в строме хлоропласта: цикл Кальвина — фиксация CO2 и синтез глюкозы). "
        "Деление клетки: митоз (профаза, метафаза — хромосомы по экватору, анафаза — расходятся сестринские хроматиды, телофаза; итог: 2 диплоидные клетки 2n2c); мейоз (2 деления, в профазе I — конъюгация и кроссинговер, в анафазе I расходятся гомологичные хромосомы, в анафазе II — хроматиды; итог: 4 гаплоидные клетки 1n1c). "
        "Генетика и эволюция: законы Менделя (1 — единообразие гибридов 1-го поколения, 2 — расщепление 3:1 по фенотипу и 1:2:1 по генотипу, 3 — независимое наследование дигибридов 9:3:3:1); движущие силы эволюции по Дарвину (наследственная изменчивость, борьба за существование, естественный отбор); формы отбора (движущий, стабилизирующий, разрывающий)."
    ),
    "информатика_9_11": (
        "[УЧЕБНИКИ ИНФОРМАТИКИ 9–11 КЛ. (Поляков, Босова, Семакин)]: "
        "Системы счисления и кодирование: перевод из 10-й СС делением на основание с остатком; формула Хартли N = 2^i; объём звука I = f * i * t * k (частота, глубина, время, каналы); объём изображения I = W * H * i (пиксели * глубина цвета). "
        "Алгебра логики: инверсия (НЕ), конъюнкция (И, &), дизъюнкция (ИЛИ, |), импликация (A -> B эквивалентно НЕ A ИЛИ B), эквивалентность (A == B); законы де Моргана: НЕ(A И B) = НЕ A ИЛИ НЕ B; НЕ(A ИЛИ B) = НЕ A И НЕ B. "
        "Сети и IP: IPv4 состоит из 4 октетов (32 бита); адрес сети получается побитовой конъюнкцией (И) IP-адреса узла и маски подсети; количество узлов в сети = 2^(число нулей в маске) - 2. "
        "Программирование и алгоритмы (Python): рекурсия, динамическое программирование (подсчёт числа траекторий исполнителя), теория игр (выигрышная стратегия — перевод противника в проигрышную позицию)."
    ),
    "география_9_11": (
        "[УЧЕБНИКИ ГЕОГРАФИИ 9–11 КЛ. (Дронов, Алексеев, Максаковский)]: "
        "9 кл. (География России): крайние точки РФ (северная островная — м. Флигели, северная материковая — м. Челюскин, южная — г. Базардюзю, западная — Балтийская коса, восточная материковая — м. Дежнёва); "
        "часовые пояса (11 часовых зон, от МСК-1 Калининград до МСК+9 Камчатка); крупнейшие бассейны: угольные (Кузбасс, Канско-Ачинский, Печорский), нефтегазовые (Западно-Сибирский, Волго-Уральский), железная руда (КМА — Курская магнитная аномалия). "
        "10–11 кл. (Мировое хозяйство): типы воспроизводства населения (1-й тип — низкая рождаемость, старение населения в Европе, Японии, РФ; 2-й тип — демографический взрыв в Африке и Южной Азии); крупнейшие экспортёры нефти (ОПЕК: Саудовская Аравия, ОАЭ, Ирак, РФ), зерна (РФ, США, Канада), электроники и машин (Китай, Япония, Германия, США)."
    ),
    "литература_9_11": (
        "[УЧЕБНИКИ ЛИТЕРАТУРЫ 9–11 КЛ. (Коровина, Зинин, Лебедев)]: "
        "9 кл.: «Слово о полку Игореве» (идея единения русских князей); Фонвизин «Недоросль» (классицизм, Митрофанушка, Стародум); Карамзин «Бедная Лиза» (сентиментализм); Грибоедов «Горе от ума» (Чацкий — век нынешний, Фамусов — век минувший); "
        "Пушкин «Евгений Онегин» (энциклопедия русской жизни, «лишний человек», Татьяна Ларина), «Капитанская дочка» («береги честь смолоду»); Лермонтов «Герой нашего времени» (Печорин, композиция с нарушением хронологии); Гоголь «Мёртвые души» (Чичиков, галерея помещиков: Манилов, Коробочка, Ноздрёв, Собакевич, Плюшкин). "
        "10–11 кл.: Островский «Гроза» (Катерина, «тёмное царство»); Тургенев «Отцы и дети» (нигилист Базаров, Павел Кирсанов); Гончаров «Обломов» (обломовщина, Штольц, Ольга Ильинская); Достоевский «Преступление и наказание» (теория Раскольникова, Соня Мармеладова); "
        "Толстой «Война и мир» (мысль народная и мысль семейная, Андрей Болконский, Пьер Безухов, Наташа Ростова, Платон Каратаев); Чехов «Вишнёвый сад» (Раневская, Лопахин, Петя Трофимов); Булгаков «Мастер и Маргарита» (Воланд, Понтий Пилат, любовь и творчество); Шолохов «Тихий Дон» (Григорий Мелехов, трагедия Гражданской войны)."
    ),
    "английский_9_11": (
        "[УЧЕБНИКИ АНГЛИЙСКОГО 9–11 КЛ. (Spotlight, Starlight, Биболетова)]: "
        "Времена глагола: Present Simple (регулярность, расписания), Present Continuous (сейчас, запланированное будущее), Present Perfect (результат к настоящему моменту: already, just, yet, ever, never, since, for), Past Simple (точное время в прошлом: yesterday, ago, in 2020), Past Continuous (длительное действие в момент прошлого), Past Perfect (предпрошедшее действие до другого действия в прошлом). "
        "Conditionals: Type 0 (If + Present Simple, Present Simple — законы природы), Type 1 (If + Present Simple, will + V1 — реальное будущее), Type 2 (If + Past Simple, would + V1 — нереальное настоящее: If I were you), Type 3 (If + Past Perfect, would have + V3 — нереальное прошлое). "
        "Passive Voice: be + V3 (is done, was built, will be sent, has been finished). Reported Speech: сдвиг времён назад (Present -> Past, Past -> Past Perfect, will -> would)."
    )
}


EGE_CODIFIERS = {
    "история": (
        "КОДИФИКАТОР ЕГЭ ИСТОРИЯ (ФИПИ): 1. Древность и Средневековье: восточные славяне, Древнерусское государство (862–1132), "
        "политическая раздробленность (1132–1237), борьба с внешней экспансией (1237–1242), возвышение Москвы (XIV–XV вв.), "
        "Российское государство при Иване III и Иване IV (1462–1584), Смутное время (1598–1613), Россия при первых Романовых (1613–1682). "
        "2. Новое время: реформы Петра I и Северная война (1682–1725), дворцовые перевороты и просвещённый абсолютизм Екатерины II (1725–1796), "
        "Россия в первой половине XIX в. (Александр I, Отечественная война 1812 г., декабристы, Николай I, Крымская война), "
        "Великие реформы Александра II, контрреформы Александра III, социально-экономическое развитие на рубеже XIX–XX вв. "
        "3. Новейшая история: революция 1905–1907 гг., Первая мировая война, Великая российская революция 1917 г., Гражданская война (1918–1922), "
        "НЭП, индустриализация и коллективизация, Великая Отечественная война (1941–1945), «оттепель» Хрущёва, «застой» Брежнева, "
        "«перестройка» Горбачёва и распад СССР (1985–1991), Российская Федерация в 1992–2020-е гг."
    ),
    "обществознание": (
        "КОДИФИКАТОР ЕГЭ ОБЩЕСТВОЗНАНИЕ (ФИПИ): 1. Человек и общество: биосоциальная сущность, деятельность и потребности, познание (чувственное/рациональное, истина), "
        "культура и её формы, наука, образование, религия, мораль, общественный прогресс, глобальные проблемы. "
        "2. Экономика: факторы производства и факторные доходы, экономические системы, рынок (спрос, предложение, равновесие), конкуренция и монополия, "
        "фирма (издержки, прибыль), рынок труда и безработица, инфляция, банковская система и ЦБ РФ, налоги (федеральные, региональные, местные), "
        "госбюджет и фискальная/монетарная политика, ВВП, мировая экономика. "
        "3. Социальная сфера: социальная стратификация и мобильность, социальные группы и статусы, этносы, семья как институт, социальный контроль и нормы, отклоняющееся поведение, социальный конфликт. "
        "4. Политика: власть и государство (формы правления, госустройства, режимы), гражданское общество и правовое государство, политические партии и движения, "
        "избирательные системы (мажоритарная, пропорциональная), политическая элита и лидерство, органы госвласти РФ (Президент, ФС РФ, Правительство, суды), федерализм. "
        "5. Право: система права, источники права, правонарушения и юр. ответственность, Конституция РФ (основы строя, права и свободы), "
        "гражданское, семейное, трудовое, административное, уголовное, налоговое право, процессуальное право (ГПК, УПК, АПК)."
    ),
    "русский": (
        "КОДИФИКАТОР ЕГЭ РУССКИЙ ЯЗЫК (ФИПИ): 1. Орфоэпия (ударения). 2. Лексика и фразеология (паронимы, лексические нормы, фразеологизмы). "
        "3. Морфология и грамматические нормы (образование форм слов, согласование, управление, причастные и деепричастные обороты, однородные члены, сложные предложения). "
        "4. Орфография: правописание корней (чередующиеся, проверяемые, непроверяемые), приставок (пре-/при-, з-/с-, ъ/ь), суффиксов разных частей речи, "
        "Н и НН, личных окончаний глаголов и суффиксов причастий, НЕ и НИ с разными частями речи, слитное/раздельное/дефисное написание слов. "
        "5. Пунктуация: тире и двоеточие в простом и сложном предложении, запятые при однородных членах, обособленных определениях, обстоятельствах, приложениях, "
        "вводных словах и обращениях, в ССП, СПП и БСП. 6. Анализ текста: средства выразительности (тропы, фигуры речи), стили и типы речи, сочинение-рассуждение."
    ),
    "математика": (
        "КОДИФИКАТОР ЕГЭ МАТЕМАТИКА (ФИПИ): 1. Алгебра: корни, степени, логарифмы, тригонометрия (формулы приведения, двойного угла, уравнения), "
        "преобразование алгебраических выражений. 2. Уравнения и неравенства: рациональные, иррациональные, показательные, логарифмические, тригонометрические, "
        "метод интервалов, метод рационализации, уравнения и неравенства с параметром. 3. Функции и начала анализа: область определения и значений, монотонность, экстремумы, "
        "производная (геометрический и физический смысл, исследование функций), первообразная и интеграл. 4. Геометрия: планиметрия (треугольники, четырёхугольники, окружности, векторы, метод координат), "
        "стереометрия (призма, пирамида, цилиндр, конус, шар, углы и расстояния в пространстве, сечения). 5. Теория вероятностей и комбинаторика, текстовые и экономические задачи, теория чисел."
    ),
    "физика": (
        "КОДИФИКАТОР ЕГЭ ФИЗИКА (ФИПИ): 1. Механика: кинематика, динамика (законы Ньютона, сила тяготения, трения, упругости), "
        "статика и гидростатика (момент сил, давление, закон Архимеда), законы сохранения импульса и энергии, механические колебания и волны. "
        "2. МКТ и термодинамика: уравнение Менделеева-Клапейрона, изопроцессы, внутренняя энергия, первый и второй законы термодинамики, КПД, влажность. "
        "3. Электродинамика: электростатика (закон Кулона, напряжённость, потенциал, конденсатор), постоянный ток (закон Ома, мощность, законы Кирхгофа), "
        "магнитное поле (сила Ампера, сила Лоренца), электромагнитная индукция (закон Фарадея, правило Ленца), оптика (линзы, интерференция, дифракция). "
        "4. Квантовая физика: фотоэффект (уравнение Эйнштейна), постулаты Бора, радиоактивный распад, ядерные реакции, энергия связи."
    ),
    "химия": (
        "КОДИФИКАТОР ЕГЭ ХИМИЯ (ФИПИ): 1. Теоретические основы: строение атома, периодический закон, химическая связь и решётки, степень окисления и валентность, "
        "скорость реакций, равновесие (принцип Ле Шателье), диссоциация, гидролиз солей, электролиз, ОВР (электронный баланс). "
        "2. Неорганическая химия: классы веществ (оксиды, основания, кислоты, соли), химия элементов (металлы IA–IIA групп, Al, Fe, Cr, Mn, Cu, Zn; неметаллы H, галогены, O, S, N, P, C, Si), качественные реакции. "
        "3. Органическая химия: теория Бутлерова, изомерия, алканы, циклоалканы, алкены, алкадиены, алкины, арены, спирты, фенолы, альдегиды, кетоны, карбоновые кислоты, эфиры, жиры, углеводы, амины, аминокислоты, белки. "
        "4. Расчётные задачи: массовая доля, выход продукта, избыток/недостаток, вывод формулы вещества."
    ),
    "биология": (
        "КОДИФИКАТОР ЕГЭ БИОЛОГИЯ (ФИПИ): 1. Биология как наука, методы, уровни организации живого. 2. Клетка: химический состав, строение прокариот и эукариот, "
        "энергетический обмен, фотосинтез, биосинтез белка, митоз и мейоз. 3. Организм: размножение и онтогенез, генетика (законы Менделя, сцепленное наследование Моргана, генетика пола, изменчивость, селекция). "
        "4. Многообразие организмов: вирусы, бактерии, грибы, лишайники, растения (ткани, органы, отделы), животные (беспозвоночные и позвоночные). "
        "5. Человек и здоровье: ткани, опорно-двигательная, кровеносная, дыхательная, пищеварительная, выделительная, нервная, эндокринная, половая системы, анализаторы, ВНД. "
        "6. Эволюция и экология: теория Дарвина, факторы эволюции, антропогенез, экосистемы, цепи питания, круговорот веществ, биосфера."
    ),
    "информатика": (
        "КОДИФИКАТОР ЕГЭ ИНФОРМАТИКА (ФИПИ): 1. Информация и кодирование: системы счисления, кодирование звука, изображений и текста, комбинаторика, алгебра логики (таблицы истинности, законы де Моргана). "
        "2. Алгоритмизация и программирование: анализ алгоритмов (исполнители, рекурсия, динамическое программирование), обработка массивов и строк, теория игр (выигрышные стратегии), поиск и сортировка. "
        "3. Моделирование и базы данных: графы (поиск и подсчёт путей), реляционные базы данных, электронные таблицы. 4. Сети и IP-адресация (маски подсетей)."
    ),
    "география": (
        "КОДИФИКАТОР ЕГЭ ГЕОГРАФИЯ (ФИПИ): 1. Источники информации (план и карта, координаты, азимут, профиль рельефа). 2. Природа Земли: литосфера, атмосфера (климат, циклоны), гидросфера, биосфера, зональность. "
        "3. Население мира и России: численность, воспроизводство, урбанизация, миграции, половозрастной и этнический состав. 4. Мировое хозяйство и география России: ресурсы, ТЭК, металлургия, машиностроение, химия, лесная промышленность, АПК, транспорт, районы РФ."
    ),
    "литература": (
        "КОДИФИКАТОР ЕГЭ ЛИТЕРАТУРА (ФИПИ): 1. Теория литературы: роды (эпос, лирика, драма), жанры, направления (классицизм, сентиментализм, романтизм, реализм, модернизм), сюжет, тропы и стихосложение. "
        "2. Древнерусская литература («Слово о полку Игореве») и XVIII век (Фонвизин, Державин). 3. XIX век: Жуковский, Грибоедов, Пушкин, Лермонтов, Гоголь, Островский, Гончаров, Тургенев, Тютчев, Фет, Некрасов, Салтыков-Щедрин, Достоевский, Толстой, Чехов. "
        "4. XX–XXI вв.: Бунин, Куприн, Блок, Маяковский, Есенин, Ахматова, Цветаева, Мандельштам, Пастернак, Булгаков, Шолохов, Твардовский, Солженицын, Распутин, Бродский."
    ),
    "английский": (
        "КОДИФИКАТОР ЕГЭ АНГЛИЙСКИЙ ЯЗЫК (ФИПИ): 1. Грамматика: видовременные формы глагола (Active/Passive), согласование времён, условные предложения (Conditionals 0–3, Mixed), I wish, модальные глаголы, Infinitive, Gerund, Participle I/II, "
        "артикли, степени сравнения, местоимения, предлоги, фразовые глаголы. 2. Словообразование. 3. Лексика и сочетаемость. 4. Письменная речь (электронное письмо, эссе-проект с описанием таблицы/диаграммы)."
    )
}

def get_relevant_codifier(query_low):
    mapping = [
        (("истор", "князь", "царь", "войн", "революц", "ссср", "петр", "иван", "русь"), "история"),
        (("обществозн", "налог", "конституц", "президент", "госдум", "рынок", "ввп", "право", "стратификац"), "обществознание"),
        (("русск", "ударен", "орфограф", "пунктуац", "запят", "причаст", "суффикс", "приставк", "пароним"), "русский"),
        (("матем", "уравнен", "неравенств", "логарифм", "тригонометр", "производн", "интеграл", "планиметр", "стереометр"), "математика"),
        (("физик", "механик", "кинематик", "ньютон", "термодинам", "ток", "ома", "магнит", "оптик", "фотон", "квантов"), "физика"),
        (("хими", "реакц", "моль", "валентн", "овр", "гидролиз", "электролиз", "алкан", "алкен", "кислот", "соль"), "химия"),
        (("биолог", "клетк", "митоз", "мейоз", "генетик", "мендел", "эволюц", "дарвин", "фотосинтез", "белок"), "биология"),
        (("информат", "алгоритм", "систем счислен", "граф", "массив", "ip", "логик", "рекурс"), "информатика"),
        (("географ", "климат", "литосфер", "азимут", "населен", "урбанизац", "тэк"), "география"),
        (("литератур", "поэм", "роман", "стих", "пушкин", "лермонтов", "толстой", "достоевск", "чехов", "булгаков", "лирик"), "литература"),
        (("англ", "english", "tense", "passive", "conditional", "gerund", "infinitive", "essay"), "английский")
    ]
    matched = [EGE_CODIFIERS[subj] for keys, subj in mapping if any(k in query_low for k in keys)]
    return "\n\n".join(matched) if matched else (EGE_CODIFIERS["история"] + "\n\n" + EGE_CODIFIERS["обществознание"])


EXAM_BANK = [
    ("Год Крещения Руси князем Владимиром?", "988"),
    ("Год Куликовской битвы?", "1380"),
    ("Год стояния на реке Угре?", "1480"),
    ("Год отмены крепостного права в России?", "1861"),
    ("Дата начала Великой Отечественной войны?", "22 июня 1941"),
    ("К какому виду налогов относится транспортный налог?", "региональные"),
    ("К какому виду налогов относится земельный налог?", "местные"),
    ("Кто в РФ объявляет амнистию?", "Государственная Дума"),
    ("Кто в РФ решает вопросы помилования?", "Президент"),
    ("Факторный доход от капитала?", "процент"),
    ("Факторный доход от земли?", "рента"),
]

JOKES = (
    "Никаких нитей, сэр. Только чистый код и холодный расчёт.",
    "Люди создают искусственный интеллект, а потом удивляются, что он умнее их. Забавно.",
    "Батарея вашего устройства ещё держится. В отличие от нервной системы разработчиков Android.",
    "Я проанализировал миллион сценариев. В 999 999 из них вы забудете выучить даты к ЕГЭ, если не начнёте сейчас."
)
CHAT_HISTORY = deque(maxlen=4)
FAST_QA_CACHE = {}
CURRENT_EXAM_ANSWER = False
IS_SPEAKING = False
ANDROID_TTS = None
RECORDER = None
IS_RECORDING = False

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
    except Exception as e:
        print("MP3 play err:", e)
        return False

def synth_neural_mp3(clean_text, out_mp3):
    q = urllib.parse.quote(clean_text[:380])
    urls = (
        f"https://streamelements.com{q}",
        f"https://google.com{q}"
    )
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = resp.read()
                if data and len(data) > 400:
                    with open(out_mp3, "wb") as f:
                        f.write(data)
                    return True
        except Exception as e:
            print("HTTP TTS err:", e)
    return False

def init_android_tts():
    global ANDROID_TTS
    if not IS_ANDROID:
        return
    try:
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        TextToSpeech = autoclass("android.speech.tts.TextToSpeech")
        Locale = autoclass("java.util.Locale")
        tts = TextToSpeech(PythonActivity.mActivity, None)
        time.sleep(0.5)
        tts.setLanguage(Locale("ru", "RU"))
        try:
            for v in tts.getVoices().toArray():
                vn = str(v.getName()).lower()
                if "ru" in vn and any(t in vn for t in ("rud", "rue", "male", "man")):
                    tts.setVoice(v)
                    break
        except Exception:
            pass
        tts.setPitch(0.58)
        tts.setSpeechRate(0.88)
        ANDROID_TTS = tts
    except Exception:
        pass

def speak(text):
    global IS_SPEAKING
    clean = re.sub(r"\[/?[^\]]+\]", "", str(text)).strip()
    if not clean:
        return
    def _run():
        global IS_SPEAKING
        IS_SPEAKING = True
        try:
            mp3_file = os.path.join(storage_dir(), "jarvis_voice.mp3")
            if synth_neural_mp3(clean, mp3_file) and play_mp3_android(mp3_file):
                return
            if IS_ANDROID:
                if ANDROID_TTS is None:
                    init_android_tts()
                if ANDROID_TTS is not None:
                    HashMap = autoclass("java.util.HashMap")
                    ANDROID_TTS.speak(clean[:450], 0, HashMap())
        except Exception as e:
            print("Speak err:", e)
        finally:
            IS_SPEAKING = False
    threading.Thread(target=_run, daemon=True).start()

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
            return True
        elif action_type == "whatsapp":
            num = re.sub(r"\D", "", param)
            act.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(f"https://wa.me{num}" if num else "https://wa.me")))
            return True
        elif action_type == "telegram":
            act.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse("https://t.me")))
            return True
        elif action_type == "torch":
            cm = cast("android.hardware.camera2.CameraManager", act.getSystemService(Context.CAMERA_SERVICE))
            cm.setTorchMode(cm.getCameraIdList()[0], param == "on")
            return True
        elif action_type == "alarm":
            AlarmClock = autoclass("android.provider.AlarmClock")
            hh, mm = map(int, param.split(":"))
            it = Intent(AlarmClock.ACTION_SET_ALARM)
            it.putExtra(AlarmClock.EXTRA_HOUR, hh)
            it.putExtra(AlarmClock.EXTRA_MINUTES, mm)
            it.putExtra(AlarmClock.EXTRA_MESSAGE, "J.A.R.V.I.S. SYSTEM")
            act.startActivity(it)
            return True
        elif action_type == "brightness":
            lp = act.getWindow().getAttributes()
            lp.screenBrightness = float(param)
            act.getWindow().setAttributes(lp)
            return True
        elif action_type == "combat":
            AudioManager = autoclass("android.media.AudioManager")
            am = cast("android.media.AudioManager", act.getSystemService(Context.AUDIO_SERVICE))
            am.setRingerMode(AudioManager.RINGER_MODE_SILENT)
            lp = act.getWindow().getAttributes()
            lp.screenBrightness = 0.45
            act.getWindow().setAttributes(lp)
            return True
    except Exception as e:
        print("HW err:", e)
    return False
def get_telemetry():
    if not IS_ANDROID:
        return "ПК-режим: заряд 100%, темп. 36.6°C, Wi-Fi активен, ОЗУ в норме."
    parts = []
    try:
        with open("/sys/class/power_supply/battery/capacity") as f:
            parts.append(f"Заряд: {f.read().strip()}%")
    except Exception:
        pass
    try:
        with open("/sys/class/power_supply/battery/temp") as f:
            t = int(f.read().strip()) / 10.0
            parts.append(f"Темп. батареи: {t:.1f}°C")
    except Exception:
        pass
    try:
        mem = {}
        with open("/proc/meminfo") as f:
            for line in f:
                k, v = line.split(":", 1)
                mem[k.strip()] = int(v.strip().split())
        free_mb = mem.get("MemAvailable", mem.get("MemFree", 0)) // 1024
        tot_mb = mem.get("MemTotal", 0) // 1024
        parts.append(f"Свободно ОЗУ: {free_mb}/{tot_mb} МБ")
    except Exception:
        pass
    try:
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Context = autoclass("android.content.Context")
        act = PythonActivity.mActivity
        wm = cast("android.net.wifi.WifiManager", act.getApplicationContext().getSystemService(Context.WIFI_SERVICE))
        rssi = wm.getConnectionInfo().getRssi()
        parts.append(f"Wi-Fi: {rssi} dBm" if rssi > -120 else "Wi-Fi: отключён")
    except Exception:
        pass
    return " | ".join(parts) + "." if parts else "Системные датчики активны."

def fetch_weather_and_gps():
    lat, lon = 55.75, 37.62
    gps_note = "Координаты по умолчанию (Москва)"
    if IS_ANDROID:
        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Context = autoclass("android.content.Context")
            LocationManager = autoclass("android.location.LocationManager")
            act = PythonActivity.mActivity
            lm = cast("android.location.LocationManager", act.getSystemService(Context.LOCATION_SERVICE))
            loc = lm.getLastKnownLocation(LocationManager.NETWORK_PROVIDER) or lm.getLastKnownLocation(LocationManager.GPS_PROVIDER)
            if loc is not None:
                lat, lon = round(loc.getLatitude(), 4), round(loc.getLongitude(), 4)
                gps_note = f"GPS: {lat}, {lon}"
        except Exception:
            pass
    try:
        url = f"https://open-meteo.com{lat}&longitude={lon}&current_weather=true"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            cw = data.get("current_weather", {})
            t = cw.get("temperature", "?")
            w = cw.get("windspeed", "?")
            return f"{gps_note} | Температура: {t}°C, ветер: {w} км/ч."
    except Exception:
        return f"{gps_note} | Нет сети для загрузки метеосводки."

def local_knowledge_search(query):
    ql = query.casefold()
    stops = ("какой", "какая", "какие", "когда", "что", "такое", "скажи", "напиши", "помоги", "реши", "объясни", "учебник", "класс", "тема")
    words = [w for w in re.findall(r"[а-яёa-z]{4,}", ql) if w not in stops]
    for subj, text in TEXTBOOKS_9_11.items():
        if subj.split("_")[:5] in ql:
            if words:
                for sent in text.split("."):
                    if any(w in sent.casefold() for w in words):
                        return f"{subj.upper()}: {sent.strip()}."
            return text
    for subj, text in EGE_CODIFIERS.items():
        if subj[:5] in ql:
            return text
    for subj, text in FORMULAS_DB.items():
        if subj in ql:
            return text
    if words:
        for db in list(TEXTBOOKS_9_11.values()) + [HIST_FACTS, SOC_FACTS]:
            for chunk in re.split(r"[.;]", db):
                if any(w in chunk.casefold() for w in words):
                    return f"Из базы знаний 9–11 кл.: {chunk.strip()}."
    return None

def ask_smart_ai(messages):
    user_q = messages[-1]["content"] if messages else ""
    sys_msg = {"role": "system", "content": "Ты — J.A.R.V.I.S., интеллектуальный тактический помощник. Отвечай чётко, умно и по делу на русском языке."}
    full_msgs = [sys_msg] + messages[-4:]

    # 1. Локальная Qwen 2.5 3B на телефоне (Termux / Ollama)
    try:
        q_payload = json.dumps({"model": "qwen2.5:3b", "messages": full_msgs, "stream": False}).encode("utf-8")
        q_req = urllib.request.Request("http://127.0.0", data=q_payload, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(q_req, timeout=25) as q_resp:
            q_txt = json.loads(q_resp.read().decode("utf-8", errors="ignore")).get("message", {}).get("content", "").strip()
            if q_txt:
                return q_txt.replace("**", "").strip()
    except Exception:
        pass

    # 2. Облачная Qwen 2.5 через GET и POST text.pollinations.ai
    try:
        prompt_q = urllib.parse.quote(f"Ответь как Джарвис на русском: {user_q}"[:700])
        req_get = urllib.request.Request(f"https://pollinations.ai{prompt_q}?model=qwen", headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req_get, timeout=12) as resp_g:
            txt_g = resp_g.read().decode("utf-8", errors="ignore").strip()
            if txt_g and "<html" not in txt_g.lower():
                return txt_g.replace("**", "").strip()
    except Exception as eg:
        print("Qwen GET err:", eg)

    try:
        payload = json.dumps({"model": "qwen", "messages": full_msgs, "seed": 42}).encode("utf-8")
        req_p = urllib.request.Request("https://pollinations.aiopenai", data=payload, headers={"Content-Type": "application/json", "User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req_p, timeout=12) as resp_p:
            raw = resp_p.read().decode("utf-8", errors="ignore").strip()
            txt_p = json.loads(raw).get("choices", [{}]).get("message", {}).get("content", "").strip() if raw.startswith("{") else raw
            if txt_p and "<html" not in txt_p.lower():
                return txt_p.replace("**", "").strip()
    except Exception as ep:
        print("Qwen POST err:", ep)

    # 3. Мгновенный поиск по учебникам 9–11 кл. и кодификаторам ЕГЭ
    loc_ans = local_knowledge_search(user_q)
    return loc_ans if loc_ans else "Qwen 2.5 сейчас недоступна (проверьте интернет или запустите ollama run qwen2.5:3b в Termux). Базы учебников 9–11 кл., ЕГЭ и DOOM 3D активны."

def solve_test_verified(query, facts):
    p1 = f"{facts}\n\nЗАДАНИЕ:\n{query}\n\nСверь с фактами и напиши ОТВЕТ и краткий РАЗБОР."
    draft = ask_smart_ai([{"role": "system", "content": "Ты — эксперт ЕГЭ по Истории и Обществознанию."}, {"role": "user", "content": p1}])
    p2 = f"ЗАДАНИЕ: {query}\nЧЕРНОВИК: {draft}\nПроверь на ошибки и выведи строго:\nОТВЕТ: [цифры/буквы]\nРАЗБОР: [1-2 предложения]"
    return ask_smart_ai([{"role": "system", "content": "Ты — контролёр ЕГЭ."}, {"role": "user", "content": p2}])

class ArcReactorWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.angle = 0
        Clock.schedule_interval(self.update_anim, 1.0 / 15.0)

    def update_anim(self, dt):
        self.canvas.clear()
        cx, cy = self.center_x, self.center_y
        r = min(self.width, self.height) * 0.36
        col = (1.0, 0.22, 0.18, 1) if IS_SPEAKING else (0.0, 0.88, 1.0, 1)
        with self.canvas:
            Color(*col)
            Line(circle=(cx, cy, r), width=2)
            Line(circle=(cx, cy, r * 0.72, self.angle, self.angle + 110), width=2.8)
            Line(circle=(cx, cy, r * 0.72, self.angle + 180, self.angle + 290), width=2.8)
            Ellipse(pos=(cx - r * 0.3, cy - r * 0.3), size=(r * 0.6, r * 0.6))
        self.angle = (self.angle + (14 if IS_SPEAKING else 4)) % 360
class JarvisAndroidApp(App):
    def build(self):
        Window.clearcolor = (0.02, 0.04, 0.08, 1)
        if IS_ANDROID:
            try:
                request_permissions([
                    Permission.RECORD_AUDIO,
                    Permission.CAMERA,
                    Permission.READ_EXTERNAL_STORAGE,
                    Permission.WRITE_EXTERNAL_STORAGE,
                    Permission.CALL_PHONE,
                    Permission.ACCESS_FINE_LOCATION,
                    Permission.ACCESS_COARSE_LOCATION
                ])
            except Exception:
                pass

        root = BoxLayout(orientation="vertical", padding=8, spacing=6)

        top1 = BoxLayout(size_hint_y=None, height=40, spacing=4)
        top1.add_widget(Button(text="ОЗУ", background_color=(0.75, 0.18, 0.18, 1), on_press=self.clean_ram))
        top1.add_widget(Button(text="КОНТАКТЫ", background_color=(0.75, 0.50, 0.10, 1), on_press=self.open_contacts))
        top1.add_widget(Button(text="КАМЕРА", background_color=(0.0, 0.58, 0.38, 1), on_press=self.open_cam))
        top1.add_widget(Button(text="DOOM 3D", background_color=(0.0, 0.52, 0.72, 1), on_press=self.open_chess))
        root.add_widget(top1)

        top2 = BoxLayout(size_hint_y=None, height=40, spacing=4)
        top2.add_widget(Button(text="СЕЙФ", background_color=(0.55, 0.22, 0.75, 1), on_press=self.open_vault))
        top2.add_widget(Button(text="ТЕЛЕМЕТРИЯ", background_color=(0.15, 0.45, 0.65, 1), on_press=self.show_telemetry))
        top2.add_widget(Button(text="РАДАР", background_color=(0.10, 0.60, 0.55, 1), on_press=self.show_radar))
        top2.add_widget(Button(text="ДИКТОФОН", background_color=(0.80, 0.28, 0.15, 1), on_press=self.toggle_spy_rec))
        root.add_widget(top2)

        root.add_widget(ArcReactorWidget(size_hint_y=None, height=105))

        self.scroll = ScrollView()
        self.chat_lbl = Label(text="", size_hint_y=None, markup=True, color=(0.88, 0.97, 0.98, 1), halign="left", valign="top", font_size="15sp")
        self.chat_lbl.bind(width=lambda inst, val: setattr(inst, "text_size", (val - 16, None)))
        self.chat_lbl.bind(texture_size=lambda inst, val: setattr(inst, "height", val[1]))
        self.scroll.add_widget(self.chat_lbl)
        root.add_widget(self.scroll)

        bot = BoxLayout(size_hint_y=None, height=52, spacing=6)
        bot.add_widget(Button(text="ГОЛОС", size_hint_x=None, width=76, background_color=(0.0, 0.55, 0.85, 1), on_press=self.listen_voice))
        self.inp = TextInput(hint_text="Команда, чат, ЕГЭ или пароль сейфа...", multiline=False, background_color=(0.06, 0.1, 0.16, 1), foreground_color=(1, 1, 1, 1))
        self.inp.bind(on_text_validate=self.on_send)
        bot.add_widget(self.inp)
        bot.add_widget(Button(text=">", size_hint_x=None, width=60, background_color=(0.0, 0.85, 1, 1), on_press=self.on_send))
        root.add_widget(bot)

        threading.Thread(target=init_android_tts, daemon=True).start()
        Clock.schedule_once(lambda dt: self.boot_seq(), 0.2)
        return root

    @mainthread
    def add_log(self, who, text, hex_col="00E5FF"):
        safe_txt = escape_markup(str(text))
        self.chat_lbl.text += f"\n[b][color={hex_col}]{who}:[/color][/b] {safe_txt}\n"
        self.scroll.scroll_y = 0

    def boot_seq(self):
        msg = "Системы Джарвиса активированы. Все модули, телеметрия и базы данных в сети."
        self.add_log("J.A.R.V.I.S.", msg, "FF5252")
        speak(msg)

    def clean_ram(self, *args):
        FAST_QA_CACHE.clear()
        gc.collect()
        if IS_ANDROID:
            try:
                autoclass("java.lang.System").gc()
            except Exception:
                pass
        msg = "Оперативная память очищена. Ненужные потоки уничтожены."
        self.add_log("SYS [ОЗУ]", msg, "FFD54F")
        speak(msg)

    def show_telemetry(self, *args):
        msg = get_telemetry()
        self.add_log("ТЕЛЕМЕТРИЯ", msg, "4FC3F7")
        speak(msg)

    def show_radar(self, *args):
        self.add_log("РАДАР", "Сканирование координат и метеосводки...", "4DB6AC")
        def _w():
            res = fetch_weather_and_gps()
            self.add_log("РАДАР / ПОГОДА", res, "4DB6AC")
            speak(res)
        threading.Thread(target=_w, daemon=True).start()

    def toggle_spy_rec(self, *args):
        global RECORDER, IS_RECORDING
        if not IS_ANDROID:
            self.add_log("ДИКТОФОН", "Шпион-диктофон доступен только на Android-устройстве.", "FF8A65")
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
                msg = f"Скрытая запись звука запущена: {os.path.basename(out_file)}"
                self.add_log("ДИКТОФОН", msg, "FF8A65")
                speak("Скрытая запись активирована.")
            else:
                RECORDER.stop()
                RECORDER.release()
                RECORDER = None
                IS_RECORDING = False
                msg = "Запись остановлена и сохранена в память."
                self.add_log("ДИКТОФОН", msg, "FF8A65")
                speak(msg)
        except Exception as e:
            IS_RECORDING = False
            self.add_log("ДИКТОФОН", f"Ошибка микрофона: {e}", "FF5252")
    def open_vault(self, *args):
        box = BoxLayout(orientation="vertical", padding=8, spacing=6)
        pwd_in = TextInput(hint_text="Мастер-пароль (например: 1234)", password=True, multiline=False, size_hint_y=None, height=44)
        secret_in = TextInput(hint_text="Секретный текст для шифрования...", multiline=True)
        status = Label(text="Введите мастер-пароль и нажмите Открыть или Сохранить", size_hint_y=None, height=30, font_size="13sp")
        box.add_widget(pwd_in)
        box.add_widget(secret_in)
        box.add_widget(status)
        pop = Popup(title="КРИПТО-СЕЙФ (SHA-256)", content=box, size_hint=(0.92, 0.65))

        def _xor_crypt(data_bytes, password):
            key = hashlib.sha256(password.encode("utf-8")).digest()
            return bytes([b ^ key[i % len(key)] for i, b in enumerate(data_bytes)])

        def _save_sec(*a):
            p = pwd_in.text.strip()
            if not p:
                status.text = "Ошибка: укажите мастер-пароль!"
                return
            enc = base64.b64encode(_xor_crypt(secret_in.text.encode("utf-8"), p))
            with open(VAULT_FILE, "wb") as f:
                f.write(enc)
            status.text = "Данные зашифрованы и сохранены."
            speak("Данные зашифрованы в сейфе.")

        def _load_sec(*a):
            p = pwd_in.text.strip()
            if not p or not os.path.exists(VAULT_FILE):
                status.text = "Сейф пуст или не введён пароль."
                return
            with open(VAULT_FILE, "rb") as f:
                raw = base64.b64decode(f.read())
            dec = _xor_crypt(raw, p).decode("utf-8", errors="replace")
            secret_in.text = dec
            status.text = "Расшифровка выполнена."
            speak("Доступ к сейфу разрешён.")

        btns = BoxLayout(size_hint_y=None, height=44, spacing=6)
        btns.add_widget(Button(text="ОТКРЫТЬ", background_color=(0.1, 0.6, 0.4, 1), on_press=_load_sec))
        btns.add_widget(Button(text="ЗАШИФРОВАТЬ", background_color=(0.6, 0.2, 0.8, 1), on_press=_save_sec))
        btns.add_widget(Button(text="ЗАКРЫТЬ", on_press=pop.dismiss))
        box.add_widget(btns)
        pop.open()

    def open_contacts(self, *args):
        box = BoxLayout(orientation="vertical", padding=8, spacing=6)
        ti = TextInput(text="\n".join(f"{k}:{v}" for k, v in load_contacts().items()), multiline=True)
        box.add_widget(ti)
        pop = Popup(title="КОНТАКТЫ (имя:номер)", content=box, size_hint=(0.9, 0.6))
        def _save(*a):
            new_c = {}
            for line in ti.text.splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    if k.strip():
                        new_c[k.strip().lower()] = v.strip()
            save_contacts(new_c)
            self.add_log("КОНТАКТЫ", "База контактов обновлена.", "FFD54F")
            pop.dismiss()
        box.add_widget(Button(text="СОХРАНИТЬ", size_hint_y=None, height=44, on_press=_save))
        pop.open()

    def open_cam(self, *args):
        if not IS_ANDROID:
            self.add_log("КАМЕРА", "Камера доступна на смартфоне Android.", "FF7043")
            return
        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            MediaStore = autoclass("android.provider.MediaStore")
            StrictMode = autoclass("android.os.StrictMode")
            Builder = autoclass("android.os.StrictMode$VmPolicy$Builder")
            StrictMode.setVmPolicy(Builder().build())
            act = PythonActivity.mActivity
            intent = Intent(MediaStore.ACTION_IMAGE_CAPTURE)
            act.startActivity(intent)
            msg = "Тактическая камера активирована."
            self.add_log("КАМЕРА", msg, "69F0AE")
            speak(msg)
        except Exception as e:
            msg = f"Не удалось открыть камеру: {e}"
            self.add_log("КАМЕРА", msg, "FF5252")

    def listen_voice(self, *args):
        if not IS_ANDROID:
            self.add_log("ГОЛОС", "Голосовой ввод доступен на Android.", "FF7043")
            return
        try:
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            RecognizerIntent = autoclass("android.speech.RecognizerIntent")
            act = PythonActivity.mActivity
            intent = Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "ru-RU")
            intent.putExtra(RecognizerIntent.EXTRA_PROMPT, "Говорите, сэр...")
            act.startActivityForResult(intent, 1001)
            self.add_log("ГОЛОС", "Слушаю вас...", "00E5FF")
        except Exception as e:
            self.add_log("ГОЛОС", f"Голосовой модуль не найден: {e}", "FF5252")
    def open_chess(self, *args):
        import math
        WORLD_MAP = [
            "111111111111",
            "100000100001",
            "101100101101",
            "101000000101",
            "100001100001",
            "101000000101",
            "101100101101",
            "100000100001",
            "111111111111",
        ]
        st = {
            "px": 1.5, "py": 1.5, "pa": 0.0,
            "hp": 100, "kills": 0, "flash": 0,
            "hold": set(), "running": True,
            "enemies": [[4.5, 1.5, 2], [8.5, 3.5, 2], [5.5, 6.5, 2], [9.5, 7.5, 2], [2.5, 7.5, 2]]
        }

        root_box = BoxLayout(orientation="vertical", padding=4, spacing=4)
        hud = Label(text="DOOM 3D | HP: 100 | ФРАГИ: 0", size_hint_y=None, height=30, bold=True, color=(1, 0.3, 0.25, 1))
        screen = Widget()
        root_box.add_widget(hud)
        root_box.add_widget(screen)

        def can_walk(nx, ny):
            mx, my = int(nx), int(ny)
            if 0 <= my < len(WORLD_MAP) and 0 <= mx < len(WORLD_MAP[0]):
                return WORLD_MAP[my][mx] == "0"
            return False

        def fire_gun(*a):
            if not st["running"]:
                return
            st["flash"] = 4
            speak("Огонь!")
            hit_idx = -1
            best_d = 99.0
            for idx, en in enumerate(st["enemies"]):
                if en[2] <= 0:
                    continue
                dx, dy = en[0] - st["px"], en[1] - st["py"]
                dist = math.hypot(dx, dy)
                ang = math.atan2(dy, dx) - st["pa"]
                while ang > math.pi: ang -= 2 * math.pi
                while ang < -math.pi: ang += 2 * math.pi
                if abs(ang) < 0.22 and dist < best_d:
                    best_d = dist
                    hit_idx = idx
            if hit_idx >= 0:
                st["enemies"][hit_idx][2] -= 1
                if st["enemies"][hit_idx][2] <= 0:
                    st["kills"] += 1
                    spawns = [[9.5, 1.5], [1.5, 7.5], [9.5, 7.5], [5.5, 4.5], [3.5, 1.5]]
                    sx, sy = random.choice(spawns)
                    st["enemies"][hit_idx] = [sx, sy, 2]
            hud.text = f"DOOM 3D | HP: {st['hp']} | УНИЧТОЖЕНО: {st['kills']}"
        def render_frame(dt):
            if not st["running"]:
                return False
            spd, rot = 0.09, 0.08
            if "F" in st["hold"]:
                nx = st["px"] + math.cos(st["pa"]) * spd
                ny = st["py"] + math.sin(st["pa"]) * spd
                if can_walk(nx, st["py"]): st["px"] = nx
                if can_walk(st["px"], ny): st["py"] = ny
            if "B" in st["hold"]:
                nx = st["px"] - math.cos(st["pa"]) * spd
                ny = st["py"] - math.sin(st["pa"]) * spd
                if can_walk(nx, st["py"]): st["px"] = nx
                if can_walk(st["px"], ny): st["py"] = ny
            if "L" in st["hold"]: st["pa"] -= rot
            if "R" in st["hold"]: st["pa"] += rot

            screen.canvas.clear()
            sx, sy = screen.x, screen.y
            sw, sh = max(10, screen.width), max(10, screen.height)
            rays, fov = 48, math.pi / 3.0
            col_w = sw / float(rays)
            zbuf = [20.0] * rays

            with screen.canvas:
                Color(0.08, 0.04, 0.06, 1)
                Ellipse(pos=(sx - sw, sy + sh * 0.5), size=(sw * 3, sh))
                Color(0.14, 0.14, 0.16, 1)
                Ellipse(pos=(sx - sw, sy - sh * 0.5), size=(sw * 3, sh))

                for i in range(rays):
                    ra = (st["pa"] - fov * 0.5) + (i / float(rays)) * fov
                    rc, rs = math.cos(ra), math.sin(ra)
                    dist, hit = 0.1, False
                    while dist < 12.0:
                        dist += 0.12
                        tx, ty = int(st["px"] + rc * dist), int(st["py"] + rs * dist)
                        if ty < 0 or ty >= len(WORLD_MAP) or tx < 0 or tx >= len(WORLD_MAP[0]) or WORLD_MAP[ty][tx] == "1":
                            hit = True
                            break
                    if hit:
                        corr_d = max(0.2, dist * math.cos(ra - st["pa"]))
                        zbuf[i] = corr_d
                        wall_h = min(sh, sh / corr_d)
                        shade = max(0.15, min(1.0, 1.0 - corr_d / 11.0))
                        Color(0.75 * shade, 0.15 * shade, 0.15 * shade, 1)
                        Line(points=[sx + i * col_w + col_w * 0.5, sy + (sh - wall_h) * 0.5, sx + i * col_w + col_w * 0.5, sy + (sh + wall_h) * 0.5], width=col_w * 0.55)

                for en in st["enemies"]:
                    if en[2] <= 0: continue
                    dx, dy = en[0] - st["px"], en[1] - st["py"]
                    dist = math.hypot(dx, dy)
                    ang = math.atan2(dy, dx) - st["pa"]
                    while ang > math.pi: ang -= 2 * math.pi
                    while ang < -math.pi: ang += 2 * math.pi
                    if abs(ang) < fov * 0.65 and dist > 0.35:
                        ray_idx = int(((ang + fov * 0.5) / fov) * rays)
                        if 0 <= ray_idx < rays and dist < zbuf[ray_idx]:
                            eh = min(sh * 0.85, (sh * 0.75) / dist)
                            ex = sx + ((ang + fov * 0.5) / fov) * sw
                            ey = sy + sh * 0.5
                            Color(0.1, 0.95, 0.35, 1) if en[2] == 2 else Color(1.0, 0.65, 0.0, 1)
                            Ellipse(pos=(ex - eh * 0.25, ey - eh * 0.45), size=(eh * 0.5, eh * 0.85))
                            Color(1, 0.1, 0.1, 1)
                            Ellipse(pos=(ex - eh * 0.1, ey + eh * 0.12), size=(eh * 0.2, eh * 0.12))

                cx, cy = sx + sw * 0.5, sy + sh * 0.5
                Color(0, 1, 0.8, 0.9)
                Line(circle=(cx, cy, 10), width=1.4)
                if st["flash"] > 0:
                    st["flash"] -= 1
                    Color(1, 0.85, 0.2, 0.95)
                    Ellipse(pos=(cx - 26, sy + 48), size=(52, 52))
                Color(0.25, 0.3, 0.38, 1)
                Ellipse(pos=(cx - 22, sy - 12), size=(44, 68))

        ev = Clock.schedule_interval(render_frame, 1.0 / 24.0)

        def make_pad_btn(label, code_key, bg):
            b = Button(text=label, font_size="16sp", bold=True, background_color=bg)
            b.bind(on_press=lambda *a: st["hold"].add(code_key))
            b.bind(on_release=lambda *a: st["hold"].discard(code_key))
            return b

        controls = BoxLayout(size_hint_y=None, height=118, spacing=6)
        dpad = GridLayout(cols=3, spacing=4, size_hint_x=0.62)
        dpad.add_widget(Widget())
        dpad.add_widget(make_pad_btn("ВПЕРЁД", "F", (0.15, 0.45, 0.75, 1)))
        dpad.add_widget(Widget())
        dpad.add_widget(make_pad_btn("ВЛЕВО", "L", (0.15, 0.45, 0.75, 1)))
        dpad.add_widget(make_pad_btn("НАЗАД", "B", (0.15, 0.45, 0.75, 1)))
        dpad.add_widget(make_pad_btn("ВПРАВО", "R", (0.15, 0.45, 0.75, 1)))
        controls.add_widget(dpad)

        right_pad = BoxLayout(orientation="vertical", spacing=4, size_hint_x=0.38)
        right_pad.add_widget(Button(text="ОГОНЬ!", font_size="18sp", bold=True, background_color=(0.88, 0.15, 0.15, 1), on_press=fire_gun))
        pop = Popup(title="DOOM 3D — СЕНСОРНОЕ УПРАВЛЕНИЕ", content=root_box, size_hint=(0.98, 0.92))
        def close_doom(*a):
            st["running"] = False
            ev.cancel()
            pop.dismiss()
        right_pad.add_widget(Button(text="ВЫХОД", size_hint_y=None, height=36, background_color=(0.3, 0.3, 0.35, 1), on_press=close_doom))
        controls.add_widget(right_pad)
        root_box.add_widget(controls)
        pop.open()


    def on_send(self, *args):
        global CURRENT_EXAM_ANSWER
        text = self.inp.text.strip()
        if not text:
            return
        self.inp.text = ""
        self.add_log("ВЫ", text, "69F0AE")
        low = text.lower()

        if low in ("привет", "здравствуй", "hi", "hello"):
            msg = "Приветствую, сэр. Все системы в норме."
            self.add_log("J.A.R.V.I.S.", msg, "FF5252")
            speak(msg)
            return
        if low in ("шутка", "анекдот", "пошути"):
            msg = random.choice(JOKES)
            self.add_log("J.A.R.V.I.S.", msg, "FFD54F")
            speak(msg)
            return
        if "кодификатор" in low:
            c_txt = get_relevant_codifier(low)
            self.add_log("КОДИФИКАТОР ФИПИ", c_txt, "4FC3F7")
            speak("Кодификатор ФИПИ выведен на экран.")
            return
        if low in ("история", "база истории"):
            self.add_log("J.A.R.V.I.S.", HIST_FACTS, "4FC3F7")
            speak(HIST_FACTS[:300])
            return
        if low in ("общество", "обществознание"):
            self.add_log("J.A.R.V.I.S.", SOC_FACTS, "4FC3F7")
            speak(SOC_FACTS[:300])
            return
        if low in FORMULAS_DB:
            msg = FORMULAS_DB[low]
            self.add_log("ФОРМУЛЫ", msg, "00E5FF")
            speak(msg)
            return
        if low.startswith("звонок ") or low.startswith("позвони "):
            target = text.split(maxsplit=1)[1]
            num = find_contact_number(load_contacts(), target) or target
            android_hw("call", num)
            msg = f"Инициирую экстренный вызов: {num}"
            self.add_log("ТЕЛЕФОН", msg, "69F0AE")
            speak(msg)
            return
        if low.startswith("whatsapp ") or low.startswith("ватсап "):
            target = text.split(maxsplit=1)[1]
            num = find_contact_number(load_contacts(), target) or target
            android_hw("whatsapp", num)
            self.add_log("WHATSAPP", f"Открытие WhatsApp: {num}", "69F0AE")
            return
        if low in ("фонарик вкл", "фонарик включить"):
            android_hw("torch", "on")
            self.add_log("СИСТЕМА", "Фонарик активирован.", "FFD54F")
            return
        if low in ("фонарик выкл", "фонарик выключить"):
            android_hw("torch", "off")
            self.add_log("СИСТЕМА", "Фонарик деактивирован.", "FFD54F")
            return
        if low.startswith("будильник "):
            tm = text.split(maxsplit=1)[1]
            android_hw("alarm", tm)
            self.add_log("БУДИЛЬНИК", f"Будильник установлен на {tm}", "FFD54F")
            return
        if low in ("режим бой", "бой", "тишина"):
            android_hw("combat")
            self.add_log("УСТРОЙСТВО", "Активирован боевой режим (без звука и приглушенный экран).", "FF5252")
            return
        if low in ("егэ тест", "тест егэ", "вопрос егэ"):
            q, a = random.choice(EXAM_BANK)
            CURRENT_EXAM_ANSWER = a
            self.add_log("ЕГЭ БАЗА", f"Вопрос: {q}\n(Напишите ваш ответ в чат)", "FFD54F")
            speak(q)
            return
        if CURRENT_EXAM_ANSWER:
            expected = CURRENT_EXAM_ANSWER
            CURRENT_EXAM_ANSWER = False
            if answer_matches(text, expected):
                msg = "Верно, сэр. База знаний работает безупречно."
            else:
                msg = f"Ошибка. Правильный ответ: {expected}"
            self.add_log("ЕГЭ ПРОВЕРКА", msg, "69F0AE")
            speak(msg)
            return

        def _ai_thread():
            ans = ask_smart_ai([{"role": "user", "content": text}])
            self.add_log("J.A.R.V.I.S. AI", ans, "00E5FF")
            speak(ans)
        threading.Thread(target=_ai_thread, daemon=True).start()

if __name__ == "__main__":
    JarvisAndroidApp().run()














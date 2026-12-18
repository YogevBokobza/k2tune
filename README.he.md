<div dir="rtl">

# k2tune

**כיול הדפסות בעזרת AI למדפסות Creality מסדרת K2.** מראים לסוכן הדפסה שלא יצאה טוב. הוא קורא את המדפסת, פוסל קודם סיבות של קונפיגורציה ותחזוקה, ומציע את השינוי האחד בסלייסר שהכי סביר שיתקן אותה. שום preset של הסלייסר לא נכתב לפני שאישרתם את השינוי המדויק.

[English](README.md)

> **נבדק על Creality K2 Plus Combo** (קושחה 1.1.5.5, ‏Creality Print 7.3, ‏Windows). הוא לא נבדק על K2 או K2 Pro. רוב הבדיקות אמורות לחול גם עליהן; נשמח לדיווחים.

| ה-Puck מודפס (Creat3D PLA+ על מדפסת הייחוס) | המודל |
|---|---|
| ![ה-Puck מודפס ב-PLA+](puck/photo.jpg) | ![מודל ה-Puck](puck/preview.png) |

## מה הוא עושה

<div dir="ltr">

```
You:    The corners of this box bulge and there are hairs between the pins. [photo]
Agent:  The drift check passes and CFS humidity is 16%, so it is not config or wet filament.
        Bulging corners mean pressure advance is too low for this filament. Your preset
        still has the factory 0.04. Fix PA first: the hairs may thin out with it.
        Next print: Calibration > PA Calibration, DDE, PA Pattern, 0 to 0.08, step 0.005.
You:    Done. The corners between 0.025 and 0.030 are the sharpest.
Agent:  Proposed for "Creat3D - PLA+":  pressure_advance 0.04 -> 0.028. Approve?
You:    Yes.
Agent:  Wrote "Creat3D - PLA+ [k2tune 1]". Restart the slicer and select it.
        Logged as round 12.
```

</div>

בתרגום: המשתמש מתלונן על פינות בולטות ושערות בין הפינים. הסוכן בודק שאין סטיית קונפיגורציה ושהלחות ב-CFS תקינה, מסיק ש-pressure advance נמוך מדי, ומבקש הדפסת בדיקה של PA. אחרי שהמשתמש מדווח את התוצאה, הסוכן מציע את הערך החדש, כותב אותו כ-preset חדש רק אחרי אישור, ורושם את הסבב ביומן.

‏k2tune הוא שני דברים שהסוכן טוען מהתיקייה הזאת: **שרת MCP** ‏(`k2tune-mcp`, ‏13 כלים שקוראים את המדפסת, את ה-presets של הסלייסר ואת היומן שלכם, וכותבים גרסאות preset חדשות) ו-**סקיל** ‏(`.claude/skills/k2tune`, תהליך העבודה של סבב כיול אחד, שלב אחר שלב). יש בו גם כלי שורת פקודה, `k2tune`, לעבודה בלי סוכן.

- **קורא את המדפסת** דרך Moonraker: טמפרטורות בזמן אמת, pressure advance, מקדם ה-flow, מצב שקט, לחות וסלילים ב-CFS, מוני תחזוקה, היסטוריית הדפסות, והגדרות הסלייסר שכל G-code מודפס השתמש בהן.
- **בודק סטיית קונפיגורציה (drift).** עדכוני קושחה מבטלים בשקט עריכות של שדרוגים (אורך הנסיגה של DXC2, התרמיסטור של מיטת גרפיט). ‏`k2tune drift` משווה את הקונפיגורציה החיה למה שהשדרוגים שלכם צריכים, ואומר איזו שורה להחזיר.
- **מאבחן תחזוקה קודם.** בסיס ידע ממפה כל פגם לבדיקות תחזוקה לפני הגדרות סלייסר ([`knowledge/`](knowledge/README.he.md)).
- **כותב presets של הסלייסר בבטחה.** השינויים נכנסים ל-preset חדש, ‏`<name> [k2tune N]`, ב-Creality Print או ב-OrcaSlicer. ה-preset המקורי לא משתנה אף פעם.
- **מנהל יומן ניסויים.** כל סבב נרשם עם התלונה, הממצאים והתוצאה, כך שהשיחה הבאה ממשיכה מהקודמת.
- **כולל Puck אבחוני.** הדפסה אחת של 20 דקות, וכל אלמנט בה מצביע על הגדרה אחת או שתיים ([`puck/`](puck/README.he.md)).

### מה הוא אף פעם לא עושה

- הוא אף פעם לא שולח G-code למדפסת. הלקוח של Moonraker קורא בלבד. החריג היחיד הוא `k2tune belt`, דף מקומי למותחני הרצועות, ששולח רק את שלוש פקודות הרצועה, ורק כשהמדפסת לא מדפיסה.
- הוא אף פעם לא עורך את `printer.cfg`. תיקוני קונפיגורציה מגיעים כטקסט, ואתם מחילים אותם.
- הסוכן כותב preset של הסלייסר רק אחרי שאישרתם את השינוי המדויק, וה-preset המקורי לא משתנה אף פעם. הקבצים שלו עצמו (הפרופיל ויומן הניסויים שלכם) נמצאים בתיקיית הנתונים שלכם.

## דרישות

- מדפסת Creality מסדרת K2 עם **root מופעל**, ו-Moonraker נגיש ברשת שלכם (פורט 7125).
- ‏[uv](https://docs.astral.sh/uv/) (הוא מתקין בשבילכם Python 3.11 ומעלה).
- סוכן שתומך ב-MCP: ‏[Claude Code](https://claude.com/claude-code) או [OpenCode](https://opencode.ai) מוגדרים מראש.
- ‏Creality Print 7.x או OrcaSlicer, בשביל כלי ה-presets (נבדק עם Creality Print 7.3 על Windows).

## התקנה

<div dir="ltr">

```bash
git clone https://github.com/YogevBokobza/k2tune.git
cd k2tune
uv sync
uv run k2tune init      # asks for the printer address, model and upgrades
uv run k2tune drift     # first check against the live printer
```

</div>

(ההערות בקוד: `init` שואל על כתובת המדפסת, הדגם והשדרוגים; `drift` מריץ בדיקה ראשונה מול המדפסת החיה.)

‏`k2tune init` שואל מה מותקן במדפסת שלכם. מסמנים מה שיש; מדפסת סטוק לא מסמנת כלום:

<div dir="ltr">

```
  1. [ ] Phaetus DXC2 extruder  (extruder)
  2. [ ] Micro-Swiss FlowTech hotend (M3111)  (hotend)
  3. [ ] R3men graphite bed (1000 W)  (bed)
  4. [ ] BIQU CryoGrip Pro Glacier plate  (plate)
  ...
```

</div>

לכל שדרוג יש בדיקות drift והערות תחזוקה משלו ([`k2tune/upgrades.toml`](k2tune/upgrades.toml)). השדרוג שלכם חסר? פתחו pull request; רשומה היא כמה שורות TOML.

## חיבור הסוכן

פותחים את התיקייה `k2tune` בסוכן ומתחילים לדבר. ההגדרות כבר בריפו:

| סוכן | שרת MCP | סקיל |
|---|---|---|
| ‏Claude Code | `.mcp.json` | `.claude/skills/k2tune` |
| ‏OpenCode | `opencode.json` | `.claude/skills/k2tune` |

כדי להשתמש בו מתיקייה אחרת, רושמים את השרת עם נתיב מלא:

<div dir="ltr">

```bash
claude mcp add k2tune -- uv run --project /path/to/k2tune k2tune-mcp
```

</div>

אין עדיין פרופיל? אומרים לסוכן "set up my printer" (או "תגדיר את המדפסת שלי"), והוא יקרא ל-`setup_printer` בשבילכם.

## כיול המדפסת

‏[`docs/calibration-guide.he.md`](docs/calibration-guide.he.md) עובר על כל הסדר, כמו שבוצע על מדפסת הייחוס:

| המדפסת (פעם אחת) | כל פילמנט |
|---|---|
| ‏1. בדיקה מכנית, מבחן נפילה | ‏8. מגדל טמפרטורה |
| ‏2. מתיחת רצועות (`k2tune belt`) | ‏9. ספיקה נפחית מקסימלית |
| ‏3. ‏PID, ‏rotation distance של האקסטרודר | ‏10. ‏Pressure advance |
| ‏4. פילוס המיטה בכפתורים | ‏11-12. ‏Flow, שני שלבים |
| ‏5. ‏Input shaping | ‏13. נסיגה |
| ‏6. ‏Skew | ‏14. ה-Puck |
| ‏7. ‏Z offset לכל משטח | |

את בדיקות הפילמנט מריצים מתפריט ה-Calibration של הסלייסר עצמו. המדריך נותן את הערכים לחלון ואיך לקרוא כל תוצאה. ‏[`docs/reference-printer.he.md`](docs/reference-printer.he.md) מפרט כל ערך שמדפסת הייחוס הגיעה אליו ולמה, כולל הממצאים שהפתיעו אותנו: ‏VFA משיני הרצועה שנעלם ב-120 מ"מ/שנ', מילוי gyroid שגרם לפסי גוון, ושני מותגי PLA+ בהפרש של 0.022 ב-PA.

## הנתונים שלכם נשארים אצלכם

שום מידע על המדפסת שלכם לא נשמר בריפו הזה. הפרופיל, יומן הניסויים, התמונות וההערות נשמרים בתיקיית הנתונים שלכם:

| מערכת הפעלה | תיקייה |
|---|---|
| ‏Windows | `%APPDATA%\k2tune` |
| ‏macOS | `~/Library/Application Support/k2tune` |
| ‏Linux | `~/.config/k2tune` |

‏`k2tune where` מדפיס אותה, ו-`K2TUNE_HOME` דורס אותה. קובצי Markdown שתשימו בתיקייה `notes/` שלה (למשל קובץ סטטוס שוטף) הסוכן קורא דרך `my_printer`.

## פקודות

| פקודה | מה היא עושה |
|---|---|
| `k2tune init` | יוצרת או מעדכנת את פרופיל המדפסת |
| `k2tune upgrades` | מציגה את השדרוגים ש-k2tune מכיר |
| `k2tune drift` | בודקת את הקונפיגורציה החיה מול הפרופיל; קוד יציאה 1 כשיש סטייה |
| `k2tune belt` | דף מקומי: קריאות חיות מתאי העומס של הרצועות והזזת המותחנים |
| `k2tune presets creality filament` | מציגה את ה-presets שלכם בסלייסר |
| `k2tune show creality process "<name>"` | הערכים בפועל של preset, אחרי פתרון הירושה |
| `k2tune write creality filament "<name>" key=value` | כותבת גרסת preset חדשה |
| `k2tune slider creality "<process>"` | דרגות מהירות/איכות (Fine 0.12 עד Draft 0.32) |
| `k2tune 3mf <file> creality --machine .. --process .. --filament ..` | מה קובץ 3MF שהורדתם ממליץ, מול ה-presets שלכם |
| `k2tune where` | מציגה את תיקיית הנתונים שלכם |

## מה יש בריפו

<div dir="ltr">

```
k2tune/           Python package: Moonraker client, drift check, presets, MCP server, upgrade catalog
knowledge/        defect catalog, calibration reference, maintenance, materials
puck/             the diagnostic Puck and two band-test models
printer/          optional Klipper macros: START_PRINT_V2, purge-line check
test-models/      test prints and their generators (VFA, ZAA, overhang wall; temperature and MVS fallbacks)
docs/             calibration guide, reference printer, design decisions, research
tests/            unit tests: uv run python -m unittest discover tests
```

</div>

| תיקייה | מה יש בה |
|---|---|
| `k2tune/` | חבילת ה-Python: לקוח Moonraker, בדיקת drift, ‏presets, שרת MCP, קטלוג השדרוגים |
| `knowledge/` | קטלוג פגמים, מדריך כיול לסוכן, תחזוקה, חומרים |
| `puck/` | ה-Puck האבחוני ושני מודלים לבדיקת פסים |
| `printer/` | מאקרו אופציונליים ל-Klipper: ‏`START_PRINT_V2`, בדיקת קו הניקוי |
| `test-models/` | הדפסות בדיקה וסקריפטים שמייצרים אותן (VFA, ‏ZAA, קיר overhang; גיבויים למגדל טמפרטורה ול-MVS) |
| `docs/` | מדריך הכיול, מדפסת הייחוס, החלטות התכנון, מחקר |
| `tests/` | בדיקות יחידה: `uv run python -m unittest discover tests` |

## בטיחות

אתם מריצים את זה מול המדפסת שלכם, על אחריותכם. הערות הקושחה מבוססות בחלקן על הנדסה לאחור של הקושחה המקורית, ומסומנות "unverified" (לא אומת) במקומות שלא הצלחנו לאשר. קראו מאקרו לפני שאתם מתקינים אותו, הישארו ליד המדפסת כשאתם מנסים start G-code חדש, ואף פעם אל תלחצו על "Save config" ב-Fluidd אחרי `G29` בקושחה המקורית (`knowledge/calibration.he.md` מסביר למה).

## רישיון

‏MIT, ראו [LICENSE](LICENSE). מדריך Micro-Swiss בתיקייה `docs/vendor/` לא כלול ברישיון; ראו קרדיטים.

## קרדיטים

- ידע הכיול נשען על [Ellis' Print Tuning Guide](https://ellis3dp.com/Print-Tuning-Guide/), ‏[ויקי OrcaSlicer](https://github.com/SoftFever/OrcaSlicer/wiki), ‏[התיעוד של Klipper](https://www.klipper3d.org/), הוויקי של Creality K2 Plus, והעבודה של קהילת ה-K2 על [k2-improvements](https://github.com/jamincollins/k2-improvements).
- את ה-skew מודדים עם [CaliFlower](https://vector3d.shop/) של Vector 3D.
- הערות השדרוגים מבוססות על מדריכי ההתקנה של Phaetus ‏(DXC2), ‏R3men (מיטת גרפיט) ו-BIQU ‏(CryoGrip Pro Glacier).
- **‏`docs/vendor/m3111.pdf` הוא מדריך ההתקנה של ראש ה-FlowTech ‏(M3111) של [Micro-Swiss](https://store.micro-swiss.com/).** הוא כלול כמו שהוא לנוחות ונשאר בבעלותם; רישיון ה-MIT של הפרויקט לא חל עליו.

</div>

<div dir="rtl">

# תוספות בצד המדפסת (לא חובה)

[English](README.md)

מאקרו של Klipper ששימשו במדפסת הייחוס. קראו כל קובץ לפני שאתם מתקינים אותו: הוא רץ על המדפסת שלכם.

| קובץ | מה הוא עושה | התקנה |
|---|---|---|
| `start_print_v2.cfg` | הסדר של `START_PRINT` המקורי של Creality, ועוד `Z_TILT_ADJUST` על המיטה החמה לפני ה-`G28 Z` האחרון, ערכי ברירת מחדל לפרמטרים חסרים ו-`M221 S100`. מדלג על ה-homing שלו אם הכיול האוטומטי של הסלייסר כבר רץ. | מעתיקים ל-`config/custom/`, מוסיפים `[include start_print_v2.cfg]` ל-`custom/main.cfg`, מריצים `FIRMWARE_RESTART`, ואז קוראים ל-`START_PRINT_V2` במקום `START_PRINT` ב-start G-code של הסלייסר. |
| `purge_check.cfg` | בודק את מקום קו הניקוי עם חיישן הלחץ בטמפרטורה של 140 מעלות. אם נשאר קו ניקוי מהדפסה קודמת, המאקרו מודד אותו ומדפיס את הקו החדש מעליו; מעל הגבול ההדפסה נעצרת. | ההוראות בראש הקובץ. |
| `build_start_gcode.py` | בונה את ה-start G-code של הסלייסר לבדיקת קו הניקוי מתוך preset המכונה המערכתי של Creality ל-K2 Plus, ומדפיס את ההבדלים. | `python build_start_gcode.py "<system preset json>" out.json` |

אחרי ההתקנה מוסיפים את `start_print_v2` ואת `purge_check` לשדרוגים שלכם (`k2tune init`), כדי ש-`k2tune drift` יתריע כשעדכון קושחה מוחק את ה-include.

</div>

<div dir="rtl">

# מודלים לבדיקה

[English](README.md)

עדיף להשתמש בתפריט ה-Calibration של הסלייסר (`docs/calibration-guide.he.md`). המודלים כאן מיועדים לבדיקות שאין בתפריט, או כגיבוי.

| מודל | סקריפט יצירה | שימוש |
|---|---|---|
| `vfa_bar_70x10x15.stl` | | מדפיסים ב-2-3 מהירויות של הקיר החיצוני כדי להבחין בין VFA משיני הרצועה (מרווח קבוע) לבין תהודה (המרווח משתנה עם המהירות) |
| `cube_35.stl` | | בודקים שזמן השכבה המינימלי לא מאט את הקיר החיצוני בחזרה לטווח ה-VFA |
| `overhang_wall.stl` | `make_overhang_wall.py` | קיר שהקווים שלו משנים מהירות באמצע הפאה, כדי לחפש פסי ברק במקום שבו המהירות יורדת |
| `band_block_30x30x4.5.stl` | `make_band_block.py` | בדיקת CFS רב-צבעית: פס אחד לכל החלפת צבע |
| `zaa_A.stl` .. `zaa_D.stl` | `make_zaa_test.py` | ‏Z anti-aliasing: שיפועים של 5/10/20 מעלות, כיפה ותוויות בולטות |
| `temp_tower_230_200.stl` | `make_temp_tower.py` | גיבוי: חתוך מהמגדל של Creality Print עצמו |
| `mvs_test_20_45.stl` | `make_mvs_test.py` | גיבוי: חתוך ממודל ה-max flowrate של Creality Print עצמו |

`make_temp_tower.py` ו-`make_mvs_test.py` קוראים את המודל מההתקנה של Creality Print. אם הנתיב אצלכם שונה, ערכו את `SRC` בראש הקובץ.

</div>

# gemelnet-open

כלי קוד פתוח למשיכה ולהשוואה של נתוני קופות גמל וקרנות השתלמות, ישירות מהמאגר הממשלתי "גמל-נט" ב-data.gov.il. Python 3.9 ומעלה, בלי תלויות.

## שימוש

```bash
# הורדת הנתונים ל-CSV (מ-2024 ועד היום)
python3 gemelnet.py fetch

# נתונים היסטוריים
python3 gemelnet.py fetch --dataset 1999-2022 -o history.csv

# השוואה לחודש הדיווח האחרון
python3 gemelnet.py compare --classification "קרנות השתלמות" --sort YIELD_TRAILING_3_YRS

# לפי דמי ניהול, מהנמוך לגבוה
python3 gemelnet.py compare --sort AVG_ANNUAL_MANAGEMENT_FEE --ascending
```

בדיקות: `python3 -m unittest discover -s tests -t .`

## האתר

אתר סטטי בתיקייה `site`: בלי שרת, בלי database, בלי מפתחות ובלי תלויות.

```bash
python3 build.py                              # בניית הנתונים
python3 -m http.server 8000 -d site           # צפייה ב-http://localhost:8000
```

GitHub Actions בודק עדכון פעם ביום, ועושה commit רק אם הנתונים השתנו.

### פריסה ל-Cloudflare Pages

1. Workers & Pages, יצירת פרויקט Pages, חיבור ל-repo.
2. Framework preset: None. Build command: ריק. Output directory: `site`.
3. להישאר בתוכנית Free, ולא להוסיף Functions, Workers, R2 או D1.

## מקור הנתונים ורישוי

- **קוד:** MIT, ראו `LICENSE`.
- **נתונים:** רשות שוק ההון, ביטוח וחיסכון, דרך [data.gov.il](https://data.gov.il/dataset/gemelnet). הנתונים אינם תחת MIT, אלא כפופים ל[רישיון השימוש של data.gov.il](https://data.gov.il/he/terms-of-use), שמחייב ציון מקור.
- `site/data` מכיל עיבוד של נתוני המקור לצורך האתר, וגם הוא כפוף לרישיון data.gov.il.

הפרויקט עצמאי, ואינו קשור למדינת ישראל, לרשות שוק ההון או לאתרי השוואה מסחריים, ואינו פועל בחסותם.

## הבהרה

המידע כללי ומוצג כמות שהוא. אין בו ייעוץ פנסיוני, שיווק פנסיוני או ייעוץ השקעות, והוא אינו תחליף לייעוץ מבעל רישיון. תשואות עבר אינן מבטיחות תשואות עתידיות.

# מחולל הצעות מחיר – לילך בן אהרון

## מה זה?
שרת Python שמקבל פרטי לקוח ומייצר PDF מקצועי עם הסכם ותנאים.

## קבצים נדרשים לפני העלאה

### תיקיית `fonts/` – הוסיפי את הפונטים:
```
fonts/
  Talent_FS-Thin.woff
  Talent_FS-Regular.woff
  Talent_FS-Demibold.woff2
  Talent_FS-Black.woff2
```

### קובץ `logo.svg` – הלוגו שלך (Asset_2.svg)

### קובץ `index.html` – הטופס (lilach-quote-v3.html)

## הרצה מקומית
```bash
pip install -r requirements.txt
python app.py
```

## העלאה ל-Render
1. העלי את כל הקבצים ל-GitHub
2. כנסי ל-render.com
3. New → Web Service → חברי ל-GitHub
4. בחרי את ה-repo
5. Render יזהה אוטומטית את render.yaml
6. לחצי Deploy

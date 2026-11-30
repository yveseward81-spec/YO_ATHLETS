import pathlib, re
for p in pathlib.Path('app').rglob('*.py'):
    text = p.read_text(encoding='utf-8', errors='ignore')
    clean = re.sub(r'\[cite:[^\]]*\]|\[cite_start\]|\[cite_end\]|\ufeff', '', text)
    clean = clean.replace('Theme.ACCORD', 'Theme.BG_CARD')
    p.write_text(clean, encoding='utf-8')
    print(f"Nettoyé: {p}")
print("✅ Fini - Tous les [cite] supprimés")
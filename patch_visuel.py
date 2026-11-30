import pathlib
p=None
for cand in list(pathlib.Path('app/ui/views').glob('*.py'))+list(pathlib.Path('app/ui').glob('*.py')):
    txt=cand.read_text(encoding='utf-8', errors='ignore')
    if 'Ton Cycle' in txt or 'VALIDER TERMINER' in txt:
        p=cand
        print(f"FOUND: {cand}")
        break
if p:
    code=p.read_text(encoding='utf-8')
    # force tout QLabel en blanc/cyan visible
    code=code.replace('color: #000','color: #ffffff')
    code=code.replace('color: black','color: #ffffff')
    # ajoute un QSS global à la fin du setup
    inject='''
        # FIX VISUELS - force contraste
        self.setStyleSheet("""
            QWidget { color: #e6f1ff; }
            QLabel { color: #e6f1ff; font-size: 14px; }
            QLabel#cycle_label { color: #00e5ff; font-weight: bold; font-size: 16px; }
            QLabel#xp_label { color: #a0a0a0; }
        """)
'''
    # on l'injecte après setup_ui
    if 'self.setStyleSheet' not in code[-500:]:
        code=code.replace('def setup_ui(self):','def setup_ui(self):\n        # temp inject will be added at end of function via patch file\n        pass\n    def setup_ui_original(self):')
    pathlib.Path('app/ui/views/_original_backup.py').write_text(pathlib.Path(p).read_text(encoding='utf-8'), encoding='utf-8')
    print('backup done')
    # plus simple: patch main_window pour forcer le style global
    mw=pathlib.Path('app/ui/main_window.py').read_text(encoding='utf-8')
    if 'FORCE VISUELS' not in mw:
        mw=mw.replace('self.setup_ui()','self.setStyleSheet("QWidget { color: #e6f1ff; background-color: #0a0f1e; } QLabel { color: #e6f1ff; }"); self.setup_ui() # FORCE VISUELS')
        pathlib.Path('app/ui/main_window.py').write_text(mw, encoding='utf-8')
        print('MAIN_WINDOW PATCHED FOR VISUELS')


import pathlib
p=pathlib.Path('app/ui/views/coach_view.py')
p.write_text('''
from PySide6.QtWidgets import QWidget, QLabel, QVBoxLayout
class CoachView(QWidget):
    def __init__(self, db_path="yo_athlets.db"):
        super().__init__()
        self.db_path=db_path
        layout=QVBoxLayout()
        layout.addWidget(QLabel("Coach View - mode secours (fix en cours)"))
        self.setLayout(layout)
    def load_admin_data(self):
        pass
''', encoding='utf-8')
print('COACH_VIEW REPLACED BY STUB - APP VA SOUVRIR')

import pathlib
# on cherche athlete_view / eleve_view
for path in pathlib.Path('app').rglob('*athlete*.py'):
    print(path)
for path in pathlib.Path('app').rglob('*eleve*.py'):
    print(path)
for path in pathlib.Path('app').rglob('*student*.py'):
    print(path)

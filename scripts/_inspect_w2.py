import importlib
m = importlib.import_module('sfg.generators.w2_generator')
print('module file:', getattr(m, '__file__', None))
print('\n--- file contents ---\n')
with open(m.__file__, 'r', encoding='utf8') as fh:
    print(fh.read())

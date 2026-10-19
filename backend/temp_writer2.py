import os
os.chdir(r'd:\Travel OS\backend')
base = 'src/itinerary'
with open(os.path.join(base, '__init__.py'), 'w') as f:
 f.write('from .parser import ItineraryParser, ParsingError\\n')
 f.write('from .formatter import ItineraryFormatter\\n')
 f.write('from .validator import validate_itinerary, ValidationError\\n')
print('Created __init__.py')

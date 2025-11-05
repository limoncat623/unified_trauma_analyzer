"""CTQ Configuration - Subscale definitions and scoring rules."""

CTQ_SUBSCALES = {
    'Emotional Abuse': ['ctq3_1', 'ctq8_1', 'ctq14_1', 'ctq18_1', 'ctq25_1'],
    'Physical Abuse': ['ctq9_1', 'ctq11_1', 'ctq12_1', 'ctq15_1', 'ctq17_1'],
    'Sexual Abuse': ['ctq20_1', 'ctq21_1', 'ctq23_1', 'ctq24_1', 'ctq27_1'],
    'Emotional Neglect': ['ctq5_1', 'ctq7_1', 'ctq13_1', 'ctq19_1', 'ctq28_1'],
    'Physical Neglect': ['ctq1_1', 'ctq2_1', 'ctq4_1', 'ctq6_1', 'ctq26_1']
}

CTQ_REVERSE_ITEMS = {
    'Emotional Neglect': ['ctq5_1', 'ctq7_1', 'ctq13_1', 'ctq19_1', 'ctq28_1'],
    'Physical Neglect': ['ctq2_1', 'ctq26_1']
}

CTQ_CLINICAL_CUTOFF = 13

# Childhood Narrative Detection Keywords
CHILDHOOD_INDICATORS = {
    'infancy': ['baby', 'infant', '0', '1', '2'],
    'early_childhood': ['toddler', 'preschool', '3', '4', '5'],
    'middle_childhood': ['elementary', 'grade school', '6', '7', '8', '9', '10', '11'],
    'adolescence': ['teen', 'teenager', 'adolescent', 'middle school', 'high school',
                   '12', '13', '14', '15', '16', '17'],
}

# Age extraction patterns
AGE_PATTERNS = [
    r'when i was (\d+)',
    r'i was (\d+)',
    r'at age (\d+)',
    r'age (\d+)',
    r'(\d+) years old',
]

# Parental/family context (suggests childhood)
FAMILY_CONTEXT = [
    'my father', 'my mother', 'my mom', 'my dad', 'my parent',
    'foster care', 'as a child', 'when i was young', 'growing up',
    'in school', 'at school', 'teacher', 'grade', 'childhood'
]

# Childhood trauma category (from categorization module)
CHILDHOOD_CATEGORY = 'Childhood Abuse/Neglect'

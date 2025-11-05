"""
Trauma Categorization Configuration

Contains all trauma category definitions and keywords.
Self-contained - no external dependencies.
"""

# 19 Detailed Trauma Categories with Keywords
TRAUMA_CATEGORIES = {
    'Sexual Abuse/Molestation': [
        'sexual assault', 'rape', 'sexual abuse', 'molested', 'sexual violence',
        'sexually assaulted', 'sexual trauma', 'inappropriate touching', 'fondled',
        'touched me', 'sexual molesting', 'grandfather', 'family member made me touch',
        'father touched', 'unwanted advances', 'touched inappropriately', 'molestation',
        'sexually abused', 'old man put my hands', 'take advantage', 'took my virginity',
        'sexually exploiting', 'sexual coercion', 'sexual betrayal', 'touched by',
        'oral sex', 'forced to perform', 'being held down', 'penetrat', 'sisters husband'
    ],
    'Death of Loved One': [
        'death', 'died', 'killed', 'murdered', 'suicide', 'overdose', 'sudden death',
        'losing my', 'losing a', 'losing her', 'losing him', 'losing their',
        'lost my', 'lost a', 'lost her', 'lost him', 'lost his', 'lost their', 'lost our',
        'funeral', 'passed away', 'deceased', 'child death', 'parent death',
        'cardiac arrest', 'life support', 'stroke', 'heart attack', 'brother went into',
        'passing', 'daughter dying', 'mom getting very ill', 'almost dying', 'niece being unalived',
        'best friends passing', 'friend took his life', 'mother passing away', 'father dying',
        'parents both are terminally ill', 'pass away', 'watching my niece die', 'niece die',
        'poisoned', 'coma', 'friends daughter', 'god daughter'
    ],
    'Physical/Domestic Violence': [
        'abusive relationship', 'domestic violence', 'domestic abuse', 'intimate partner violence',
        'beaten', 'beat me', 'beating me', 'hit', 'hit me', 'hitting me', 'punched', 'punch',
        'choke', 'choked', 'choking', 'strangle', 'strangled', 'strangling',
        'tried to kill me', 'trying to kill me', 'tried to kill', 'kill me', 'tried killing',
        'abusive partner', 'abusive husband', 'abusive wife', 'abusive boyfriend', 'abusive girlfriend',
        'violent partner', 'violent husband', 'violent relationship',
        'slapped', 'slap', 'kicked', 'kick me', 'kicking me',
        'threw me', 'pushed me', 'shoved me', 'grabbed me',
        'physically abusive', 'physical abuse', 'physically violent',
        'hurt me', 'hurting me', 'attacked me', 'attacking me',
        'assaulted by partner', 'assaulted by husband', 'assaulted by boyfriend',
        'threatened to kill', 'threatened me', 'threatening me'
    ],
    'Motor Vehicle Accident': ['car accident', 'car crash', 'collision', 'wreck'],
    'Medical Emergency/Trauma': ['hospital', 'surgery', 'cancer', 'medical emergency'],
    'School/Mass Violence': ['school shooting', 'mass shooting', 'shooting'],
    'Legal/Workplace Issues': ['law firm', 'firing', 'job', 'work', 'workplace'],
    'Armed Robbery/Crime': ['robbed', 'robbery', 'gunpoint', 'mugged'],
    'Natural Disaster': ['hurricane', 'tornado', 'earthquake', 'flood', 'fire'],
    'Childhood Abuse/Neglect': ['childhood abuse', 'child abuse', 'molested as child', 'foster care'],
    'Witnessing Trauma': ['witnessed', 'saw', 'watched', 'seeing', 'observed'],
    'Substance Abuse/Family Issues': ['drunk', 'alcohol', 'drug', 'addiction'],
    'Military/Combat': ['military', 'combat', 'war', 'deployed', 'soldier'],
    'Animal/Pet Loss': ['pet', 'dog', 'cat', 'euthanizing'],
    'Relationship/Divorce Issues': ['divorce', 'breakup', 'cheated', 'separated'],
    'Mental Health/Psychological': ['anxiety', 'depression', 'ptsd', 'breakdown'],
    'Birth/Pregnancy Trauma': ['stillbirth', 'miscarriage', 'childbirth', 'pregnancy'],
    'Financial/Life Stress': ['financial', 'money', 'stress', 'pandemic', 'covid'],
    'Other/Unspecified': []
}

# Nonsense response patterns
NONSENSE_PATTERNS = ['see previous', 'test', 'testing', 'asdf', 'above', 'same as', 'stated previously']

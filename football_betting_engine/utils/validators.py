REQUIRED_COLUMNS = [
    'Date', 'HomeTeam', 'AwayTeam', 'FTHG', 'FTAG', 'B365CH', 'B365CD', 'B365CA'
]


def validate_dataframe(df):
    errors = []
    for col in REQUIRED_COLUMNS:
        if col not in df.columns:
            errors.append(f'Eksik kolon: {col}')
    if len(df) == 0:
        errors.append('Veri boş.')
    return errors

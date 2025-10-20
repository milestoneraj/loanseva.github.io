import random
import re
from datetime import datetime


def convert_to_datetime(date_value):
    date_formats = ['%d-%b, %Y', '%Y-%m-%d']
    if isinstance(date_value, datetime):
        return date_value
    for fmt in date_formats:
        try:
            return datetime.strptime(date_value, fmt)
        except (ValueError, TypeError):
            continue
    # Default to a far future date if conversion fails
    return datetime.max


def fetch_max_sequence_number(details):
    max_sequence = 0
    max_id = None
    for doc in details:
        _id = doc['_id']
        # Split _id and extract the numeric part
        sequence_number = int(re.search(r'(\D+)(\d+)', _id).group(2))
        # Update max_sequence if the current number is higher
        if sequence_number > max_sequence:
            max_sequence = sequence_number
            max_id = _id
    return max_id


def capitalize_each_word(string):
    return ' '.join(word.capitalize() for word in string.split())
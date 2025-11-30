from django import template

register = template.Library()

@register.filter
def get(dictionary, key):
    """
    Gets a value from a dictionary by key
    Usage: {{ my_dict|get:key_var }}
    """
    if dictionary is None:
        return None
    
    return dictionary.get(key) 
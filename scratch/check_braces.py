"""
Bracket/Brace Balance Checker

Validates that all brackets, braces, and parentheses are properly balanced
in source code files. Provides detailed error reporting with line and column
numbers for any mismatches or unclosed brackets.

Usage:
    python check_braces.py [filepath]
    
    If no filepath is provided, defaults to src/App.jsx
"""

import sys
from pathlib import Path


def check_balance(text):
    """
    Check if brackets/braces are balanced in text.
    
    Returns:
        tuple: (is_balanced: bool, message: str, details: dict)
    """
    stack = []
    brackets = {'(': ')', '{': '}', '[': ']'}
    line_num = 1
    col_num = 1
    errors = []

    for char in text:
        # Track line and column for error reporting
        if char == '\n':
            line_num += 1
            col_num = 1
            continue

        col_num += 1

        if char in brackets:
            stack.append((char, line_num, col_num))
        elif char in brackets.values():
            if not stack:
                errors.append(f"Unmatched closing bracket '{char}' at line {line_num}, col {col_num}")
            else:
                last_bracket, last_line, last_col = stack.pop()
                if brackets[last_bracket] != char:
                    errors.append(
                        f"Mismatch at line {line_num}, col {col_num}: "
                        f"'{last_bracket}' (line {last_line}, col {last_col}) "
                        f"closed with '{char}'"
                    )

    # Check for unclosed brackets
    if stack:
        for bracket, line, col in stack:
            errors.append(f"Unclosed bracket '{bracket}' at line {line}, col {col}")

    is_balanced = len(errors) == 0
    message = "✓ All brackets balanced!" if is_balanced else f"✗ Found {len(errors)} error(s)"

    return is_balanced, message, {'errors': errors, 'line_count': line_num}


def main():
    """
    Main entry point for the bracket checker utility.
    
    Reads a file from command line argument or uses default path,
    validates bracket balance, and prints formatted results.
    
    Returns:
        int: 0 if brackets are balanced, 1 if errors found or file issues.
    """
    # Get file path from command line or use default
    if len(sys.argv) > 1:
        filepath = sys.argv[1]
    else:
        filepath = r'c:\Users\Ekaksh\OneDrive\Documents\projects\DiOxide\src\App.jsx'

    try:
        file_path = Path(filepath)
        if not file_path.exists():
            print(f"✗ File not found: {filepath}")
            return 1

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        balanced, message, details = check_balance(content)

        print(f"\n{'='*60}")
        print(f"File: {filepath}")
        print(f"Lines: {details['line_count']}")
        print(f"Status: {message}")
        print(f"{'='*60}")

        if details['errors']:
            print("\nErrors:")
            for error in details['errors']:
                print(f"  • {error}")

        print()
        return 0 if balanced else 1

    except (FileNotFoundError, IOError, UnicodeDecodeError) as e:
        print(f"✗ Error: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())

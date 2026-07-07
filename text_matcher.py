#!/usr/bin/env python3
"""
Text-based matcher - matches invoice items to files by keywords/similarity
Much better than image matching for mockups vs. raw artwork
"""

import re
from pathlib import Path
from typing import List, Tuple, Dict
from difflib import SequenceMatcher


def normalize_text(text: str) -> str:
    """Normalize text for comparison"""
    # Convert to lowercase
    text = text.lower()
    # Replace underscores, dashes, and other separators with spaces
    text = re.sub(r'[_\-\.]', ' ', text)
    # Remove other special characters
    text = re.sub(r'[^\w\s]', ' ', text)
    # Remove numbers (often timestamps or IDs in filenames)
    text = re.sub(r'\d+', ' ', text)
    # Normalize whitespace
    text = ' '.join(text.split())
    return text


def extract_keywords(text: str) -> set:
    """Extract meaningful keywords from text"""
    normalized = normalize_text(text)

    # Split into words
    words = normalized.split()

    # Remove common words (stop words)
    stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                  'of', 'with', 'is', 'are', 'was', 'were', 'inch', 'inches', 'dtf',
                  'transfer', 'custom', 'trimmed', 'trimmy', 'png', 'pdf', 'jpeg', 'jpg'}

    keywords = set()
    for word in words:
        if len(word) > 2 and word not in stop_words:
            keywords.add(word)

    return keywords


def text_similarity(text1: str, text2: str) -> float:
    """Calculate similarity between two text strings (0-1)"""
    norm1 = normalize_text(text1)
    norm2 = normalize_text(text2)

    # Use SequenceMatcher for overall similarity
    overall_sim = SequenceMatcher(None, norm1, norm2).ratio()

    # Calculate keyword overlap
    keywords1 = extract_keywords(text1)
    keywords2 = extract_keywords(text2)

    if not keywords1 or not keywords2:
        keyword_sim = 0
    else:
        common = keywords1 & keywords2
        keyword_sim = len(common) / max(len(keywords1), len(keywords2))

    # Weighted combination
    # Keyword matching is more important than overall string similarity
    score = (keyword_sim * 0.7) + (overall_sim * 0.3)

    return score


def match_items_to_files_text(invoice_items: List[Dict], files: List[Path]) -> List[Tuple]:
    """
    Match invoice items to files using text similarity
    Returns: List of (item, matched_file, confidence_score)
    """
    print(f"\n🔍 Text-based matching: {len(invoice_items)} items to {len(files)} files")

    matches = []
    used_files = set()

    for item in invoice_items:
        description = item['description']
        best_file = None
        best_score = 0

        for file in files:
            if file.name in used_files:
                continue

            # Remove extension for comparison
            filename_base = file.stem

            # Calculate similarity
            score = text_similarity(description, filename_base)

            if score > best_score:
                best_score = score
                best_file = file

        if best_file and best_score > 0.3:  # Minimum threshold
            matches.append((item, best_file, best_score))
            used_files.add(best_file.name)

            # Visual indicator
            if best_score > 0.7:
                emoji = "🟢"
            elif best_score > 0.5:
                emoji = "🟡"
            else:
                emoji = "🟠"

            print(f"   {emoji} {description[:40]:40} → {best_file.name[:40]:40} ({best_score:.0%})")
        else:
            print(f"   ❌ No match found for: {description[:40]}")

    print(f"\n   Matched {len(matches)} out of {len(invoice_items)} items")

    return matches


def test_text_matcher():
    """Test the text matcher with sample data"""

    # Sample invoice items
    items = [
        {'item_number': 1, 'description': 'Seattle Seahawks - 12 inches', 'size': '12 inches', 'quantity': 1},
        {'item_number': 6, 'description': 'Happy St. Pat TREX Day- DTF Transfer - 8 inches', 'size': '8 inches', 'quantity': 2},
        {'item_number': 7, 'description': 'On The Hunt - 8 inches', 'size': '8 inches', 'quantity': 1},
        {'item_number': 14, 'description': 'Rawr Means I Love You In Dinosaur Red - 11 inches', 'size': '11 inches', 'quantity': 1},
        {'item_number': 15, 'description': 'BUBBLEGUM COW VDAY - 12 inches', 'size': '12 inches', 'quantity': 2},
    ]

    # Sample files
    files = [
        Path('Patch_Seahawks_trimmed.png'),
        Path('1708983119-trimmy-Happy St Pat Trex Day.png'),
        Path('One_The_Hunt_trimmed.png'),
        Path('RAWR_trimmed.png'),
        Path('Cow_sunglasses_bubblegum_trimmed.png'),
    ]

    matches = match_items_to_files_text(items, files)

    print("\n" + "="*70)
    print("TEST RESULTS")
    print("="*70)

    for item, file, score in matches:
        print(f"✓ {item['description']} → {file.name} ({score:.0%})")


if __name__ == "__main__":
    test_text_matcher()

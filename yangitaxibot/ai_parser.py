"""
AI Parser module for the Taxi Bot.
Parses user messages to extract order information (passenger/driver, locations, seats).
"""
import json
import re
from typing import Optional, Dict, Any, List, Tuple
from difflib import SequenceMatcher

from config import Config


class AIParser:
    """Parser for extracting taxi order information from user messages."""
    
    def __init__(self, locations_file: str = None):
        self.locations_file = locations_file or Config.LOCATIONS_FILE
        self.locations = self._load_locations(self.locations_file)
        self.default_location = Config.DEFAULT_LOCATION

        self.passenger_keywords = [
            "boraman",
            "ketaman",
            "taxi kerak",
            "joy kerak",
            "olib keting",
            "qishloqqa qaytaman",
            "uyga qaytaman",
            "qishloq tomonga",
            "qishloqqa",
            "qishloqqa ketaman",
            "uyga",
            "uyga ketaman",
        ]

        self.driver_keywords = [
            "olib ketaman",
            "olib ketamiz",
            "joy bor",
            "bo'sh joy",
            "bosh joy",
            "yo'lovchi olaman",
            "yolovchi olaman",
            "kishiga joy bor",
            "kishi joy bor",
            "ertaga ketaman",
            "taksi olaman",
            "taxi haydayman",
            "mashina bor",
        ]

        self.return_words = [
            "qishloq",
            "qishloqqa",
            "qishloqga",
            "qishloqqa qaytaman",
            "qishloqqa qaytamiz",
            "uyga",
            "uyga ketaman",
            "uyga qaytaman",
            "uyga qaytamiz",
            "qishloq tomonga",
        ]

    def _load_locations(self, filepath: str) -> Dict[str, List[str]]:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return {"Qizilqosh": ["qizilqosh", "kizilqosh", "қизилқош"]}

    def _normalize_text(self, text: str) -> str:
        text = text.lower().strip()
        text = re.sub(r"[^\w\sа-яА-Яўғқҳёўғқҳ']", " ", text)
        text = re.sub(r"\s+", " ", text)
        return text

    def _similar(self, a: str, b: str) -> float:
        return SequenceMatcher(None, a.lower(), b.lower()).ratio()

    def _find_location(self, text: str) -> Optional[str]:
        """Find location name in text using exact match and fuzzy matching."""
        normalized = self._normalize_text(text)
        words = normalized.split()

        best_match = None
        best_score = 0.6

        for location_name, aliases in self.locations.items():
            all_variants = [location_name.lower()] + aliases

            for variant in all_variants:
                if variant in normalized:
                    return location_name

                for word in words:
                    score = self._similar(word, variant)
                    if score > best_score:
                        best_score = score
                        best_match = location_name

            for alias in aliases:
                if len(alias) > 3:
                    if alias[:3] in normalized or normalized.find(alias) != -1:
                        return location_name

        return best_match

    def _extract_seats(self, text: str) -> int:
        """Extract number of available seats from driver message."""
        patterns = [
            r"(\d+)\s*kishiga\s*joy\s*bor",
            r"(\d+)\s*kishi\s*joy\s*bor",
            r"(\d+)\s*kishilik",
            r"joy\s*bor\s*(\d+)",
            r"(\d+)\s*ta\s*joy",
        ]

        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(match.group(1))

        time_match = re.search(r"(\d{1,2}):(\d{2})", text)
        if time_match:
            return 4

        if re.search(r"ertaga|bugun|hozir", text, re.IGNORECASE):
            return 4

        return 4

    def _is_passenger(self, text: str) -> bool:
        normalized = self._normalize_text(text)

        for keyword in self.passenger_keywords:
            if keyword in normalized:
                return True

        location = self._find_location(text)
        if location:
            patterns = [
                rf"{location}\s*daman",
                rf"{location}\s*dan",
                rf"men\s+{location}",
            ]
            for pattern in patterns:
                if re.search(pattern, normalized, re.IGNORECASE):
                    return True

        if re.search(r"taxi\s*kerak|joy\s*kerak|olib\s*ket", normalized):
            return True

        return False

    def _is_driver(self, text: str) -> bool:
        normalized = self._normalize_text(text)

        for keyword in self.driver_keywords:
            if keyword in normalized:
                return True

        if re.search(r"\d{1,2}:\d{2}", normalized):
            if re.search(r"ketaman|boraman|chiquvman", normalized):
                return True

        if re.search(r"\d+\s*kishiga|\d+\s*kishi|\d+\s*ta\s*joy", normalized):
            if re.search(r"bor|ketaman|olaman", normalized):
                return True

        return False

    def _determine_direction(
        self, text: str, group_location: str
    ) -> Tuple[Optional[str], Optional[str]]:
        normalized = self._normalize_text(text)
        from_loc = None
        to_loc = None

        locations_found = []

        for loc_name in self.locations.keys():
            if loc_name.lower() in normalized:
                locations_found.append(loc_name)
            else:
                for alias in self.locations.get(loc_name, []):
                    if alias.lower() in normalized:
                        locations_found.append(loc_name)
                        break

        for return_word in self.return_words:
            if return_word in normalized:
                to_loc = group_location
                break

        if len(locations_found) >= 2:
            from_loc = locations_found[0]
            to_loc = locations_found[1]
        elif len(locations_found) == 1:
            loc = locations_found[0]

            if re.search(rf"{loc}\s*daman", normalized, re.IGNORECASE) or re.search(
                rf"{loc}\s*dan", normalized, re.IGNORECASE
            ):
                from_loc = loc
                to_loc = group_location
            elif re.search(rf"{loc}\s*ga", normalized, re.IGNORECASE) or re.search(
                rf"{loc}\s*ga\s*qayt", normalized, re.IGNORECASE
            ):
                from_loc = group_location
                to_loc = loc
            else:
                if to_loc == group_location:
                    from_loc = loc
                else:
                    from_loc = group_location
                    to_loc = loc

        if not from_loc and not to_loc:
            from_loc = group_location
            to_loc = group_location

        return from_loc, to_loc

    def parse(
        self, text: str, group_location: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        if not group_location:
            group_location = self.default_location

        normalized = self._normalize_text(text)

        is_passenger = self._is_passenger(normalized)
        is_driver = self._is_driver(normalized)

        if is_driver and is_passenger:
            if re.search(r"\d+\s*kishiga|\d+\s*kishi|\d+\s*ta\s*joy|olib\s*ket", normalized):
                is_passenger = False

        if not is_passenger and not is_driver:
            return None

        from_loc, to_loc = self._determine_direction(text, group_location)

        confidence = 0.75

        if from_loc and to_loc and from_loc != to_loc:
            confidence += 0.15

        seats = 4
        if is_driver:
            seats = self._extract_seats(text)

        order_type = "passenger" if is_passenger else "driver"

        result = {
            "type": order_type,
            "from": from_loc if from_loc else group_location,
            "to": to_loc if to_loc else group_location,
            "confidence": min(confidence, 0.99),
        }

        if order_type == "driver":
            result["seats"] = seats

        if confidence < 0.60:
            return None

        return result

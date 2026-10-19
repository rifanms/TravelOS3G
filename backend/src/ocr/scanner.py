import asyncio
import logging
import re
from typing import Dict, Any, Optional, List
from datetime import datetime

logger = logging.getLogger(__name__)

try:
    import pytesseract
    from PIL import Image, ImageFilter, ImageEnhance
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    logger.warning("Tesseract/PIL not installed - OCR unavailable, using mock")

class PassportScanner:
    MRZ_LINE1_RE = re.compile(r'^P[A-Z<][A-Z<]{3}[A-Z<]{39}$')
    MRZ_LINE2_RE = re.compile(r'^[A-Z0-9<]+[A-Z0-9<]{9}[0-9]{1}[A-Z0-9<]{15}[0-9]{7}[0-9]{1}[A-Z0-9<]{14}[0-9]{1}[0-9]{1}$')

    def __init__(self, dal=None):
        self.dal = dal
        if not TESSERACT_AVAILABLE:
            logger.warning("OCR unavailable - install pytesseract and Pillow")

    def _preprocess_image(self, image: 'Image.Image') -> 'Image.Image':
        img = image.convert('L')
        img = img.filter(ImageFilter.SHARPEN)
        enhancer = ImageEnhance.Contrast(img)
        img = enhancer.enhance(2.0)
        threshold = 128
        img = img.point(lambda p: 255 if p > threshold else 0)
        return img

    def scan_passport_sync(self, image_path: str) -> Dict[str, Any]:
        if not TESSERACT_AVAILABLE:
            return self._mock_scan_result()

        logger.info(f"Scanning passport from {image_path}")
        try:
            image = Image.open(image_path)
            processed = self._preprocess_image(image)
            text = pytesseract.image_to_string(processed, lang='eng')
            parsed = self._parse_passport_text(text)
            return {'success': True, 'data': parsed, 'raw_text': text[:500]}
        except FileNotFoundError:
            logger.error(f"File not found: {image_path}")
            return {'success': False, 'error': f'File tidak ditemukan: {image_path}'}
        except Exception as e:
            logger.error(f"OCR error: {e}")
            return {'success': False, 'error': str(e), 'data': self._parse_passport_text('')}

    async def scan_passport(self, image_path: str) -> Dict[str, Any]:
        if not TESSERACT_AVAILABLE:
            return self._mock_scan_result()
        loop = asyncio.get_event_loop()
        return await loop.run_in_executor(None, self.scan_passport_sync, image_path)

    def _mock_scan_result(self) -> Dict[str, Any]:
        return {
            'success': True, 'mock': True,
            'data': {
                'passport_number': 'A12345678', 'surname': 'SAMPLE',
                'given_names': 'USER', 'nationality': 'IDN',
                'date_of_birth': '01/01/1990', 'date_of_issue': '01/01/2020',
                'date_of_expiry': '01/01/2030', 'place_of_birth': 'JAKARTA', 'sex': 'M'
            },
            'raw_text': '[Mock OCR data - Tesseract not available]'
        }

    def _parse_mrz_lines(self, lines: List[str]) -> Optional[Dict[str, Any]]:
        mrz_lines = [l.strip() for l in lines if len(l.strip()) >= 30]
        mrz_lines = [l for l in mrz_lines if l.replace('<', '').strip()]
        if len(mrz_lines) < 2:
            return None

        line1, line2 = mrz_lines[0], mrz_lines[1]

        data = {}
        if line1.startswith('P') or line1.startswith('I') or line1.startswith('V'):
            data['doc_type'] = line1[0]
            data['issuer'] = line1[2:5].replace('<', '')

        if len(line2) >= 44:
            num_match = re.search(r'[A-Z0-9<]{9}', line2[:10])
            if num_match:
                data['passport_number'] = num_match.group(0).replace('<', '')
            data['nationality'] = line2[10:13].replace('<', '')
            dob = line2[13:19]
            if dob.isdigit() or dob.replace('<', '').isdigit():
                y, m, d = dob[:2], dob[2:4], dob[4:6]
                data['date_of_birth'] = f"{d}/{m}/19{y}" if int(y) > 30 else f"{d}/{m}/20{y}"
            data['sex'] = line2[20:21].replace('<', '')
            expiry = line2[21:27]
            if expiry.isdigit() or expiry.replace('<', '').isdigit():
                y, m, d = expiry[:2], expiry[2:4], expiry[4:6]
                data['date_of_expiry'] = f"{d}/{m}/20{y}"

        name_part = line1[5:] if line1.startswith(('P', 'I', 'V')) else line1
        if '<<' in name_part:
            parts = name_part.split('<<', 1)
            data['surname'] = parts[0].replace('<', '').strip()
            data['given_names'] = parts[1].replace('<', ' ').strip() if len(parts) > 1 else ''
        return data if data.get('passport_number') else None

    def _parse_passport_text(self, text: str) -> Dict[str, Any]:
        data = {
            'passport_number': None, 'surname': None, 'given_names': None,
            'nationality': None, 'date_of_birth': None, 'date_of_issue': None,
            'date_of_expiry': None, 'place_of_birth': None, 'sex': None
        }

        lines = text.split('\n')
        mrz_data = self._parse_mrz_lines(lines)
        if mrz_data:
            data.update(mrz_data)

        if not data['passport_number']:
            pattern = r'[A-Z]\d{7,9}'
            matches = re.findall(pattern, text)
            if matches:
                data['passport_number'] = matches[0]

        if not data['surname']:
            surname_pattern = r'(?:Surname|P<|SURNAME|Nama\s*Akhir)[:\s]*([A-Z]+)'
            sm = re.search(surname_pattern, text, re.IGNORECASE)
            if sm:
                data['surname'] = sm.group(1)

        if not data['date_of_birth'] or not data['date_of_expiry']:
            date_pattern = r'\d{2}[/-]\d{2}[/-]\d{4}'
            dates = re.findall(date_pattern, text)
            if len(dates) >= 3:
                data['date_of_birth'] = data['date_of_birth'] or dates[0]
                data['date_of_issue'] = data['date_of_issue'] or dates[1]
                data['date_of_expiry'] = data['date_of_expiry'] or dates[2]

        if not data['nationality']:
            nat_match = re.search(r'(?:Nationality|Kewarganegaraan)[:\s]*([A-Z]{3})', text, re.IGNORECASE)
            if nat_match:
                data['nationality'] = nat_match.group(1)

        return data

    async def scan_and_store(self, image_path: str, doc_type: str = 'passport') -> Dict[str, Any]:
        scan_result = await self.scan_passport(image_path)
        if not scan_result['success']:
            return scan_result

        if self.dal:
            try:
                doc_data = scan_result['data']
                expiry = doc_data.get('date_of_expiry', '')
                parsed_expiry = self._normalize_date(expiry)

                doc_id = self.dal.create_document(
                    doc_data=doc_data, doc_type=doc_type,
                    expiry_date=parsed_expiry or '2030-01-01'
                )
                return {
                    'success': True, 'document_id': doc_id, 'data': doc_data,
                    'message': f'Dokumen berhasil disimpan dengan ID {doc_id}'
                }
            except Exception as e:
                logger.error(f"Error menyimpan dokumen: {e}")
                return {'success': False, 'error': f'Gagal menyimpan: {str(e)}'}
        return scan_result

    def _normalize_date(self, date_str: str) -> Optional[str]:
        if not date_str:
            return None
        patterns = [
            (r'(\d{2})/(\d{2})/(\d{4})', lambda m: f"{m.group(3)}-{m.group(2)}-{m.group(1)}"),
            (r'(\d{2})-(\d{2})-(\d{4})', lambda m: f"{m.group(3)}-{m.group(2)}-{m.group(1)}"),
        ]
        for pattern, repl in patterns:
            m = re.match(pattern, date_str.strip())
            if m:
                return repl(m)
        return date_str

    def check_expiring_documents(self, months_threshold: int = 6) -> List[Dict[str, Any]]:
        if not self.dal:
            return []
        try:
            expiring = self.dal.get_expiring_documents(months=months_threshold)
            results = []
            for doc in expiring:
                expiry_date = doc.get('expiry_date', '')
                if expiry_date:
                    try:
                        expiry = datetime.strptime(expiry_date, '%Y-%m-%d')
                        days_remaining = (expiry - datetime.now()).days
                        results.append({
                            'document_id': doc.get('id'), 'type': doc.get('doc_type', 'unknown'),
                            'expiry_date': expiry_date, 'days_remaining': days_remaining,
                            'urgent': days_remaining < 90,
                            'passport_number': doc.get('data', {}).get('passport_number')
                        })
                    except ValueError:
                        pass
            return results
        except Exception as e:
            logger.error(f"Error checking expiring documents: {e}")
            return []

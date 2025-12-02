"""
Gemini API Service Module
Handles all interactions with Google's Gemini AI API
"""

from google import genai
from google.genai import types
import time
import re
import logging
from PIL import Image
import json
from config import Config
import os
from PIL import ImageFilter
import time
from io import BytesIO
import hashlib
import io


class GeminiService:
    """Service class for Gemini API interactions with retry/backoff for quota errors."""
    
    def __init__(self):
        """Initialize Gemini client with API key"""
        try:
            # Allow a developer stub mode to run the UI without Gemini quota
            self.stub_mode = os.getenv("GEMINI_USE_STUB", "0") in ("1", "true", "True")
            if not self.stub_mode:
                Config.validate()
                self.client = genai.Client(api_key=Config.GEMINI_API_KEY)
                self.model = Config.GEMINI_MODEL
            else:
                # In stub mode, we won't initialize a real Gemini client
                self.client = None
                self.model = None
        except Exception as e:
            raise Exception(f"Failed to initialize Gemini client: {str(e)}")

    def _execute_with_retries(self, call_fn, max_attempts: int = 3, base_delay: float = 2.0):
        """Execute a Gemini API call with retries and exponential backoff on quota errors.

        - If the API returns a quota/RESOURCE_EXHAUSTED error, this will attempt retries.
        - If a retryDelay is present in the error message, it will respect that value.
        """
        attempt = 0
        while attempt < max_attempts:
            try:
                return call_fn()
            except Exception as e:
                attempt += 1
                msg = str(e)

                # Detect quota/exhausted errors
                if 'RESOURCE_EXHAUSTED' in msg or 'quota' in msg.lower():
                    # Try to extract a retry delay in seconds from the error message
                    m = re.search(r"retryDelay['\"]?[:\s]*['\"]?(\d+)(?:\.\d+)?s", msg)
                    if m:
                        retry_delay = int(m.group(1))
                    else:
                        retry_delay = None

                    # If the API indicates a long retry delay, surface an immediate error
                    if retry_delay and retry_delay > 10:
                        raise Exception(
                            f"Gemini API quota exhausted. Please retry after ~{retry_delay} seconds. "
                            "Check your Google Cloud project quota and billing: https://ai.google.dev/gemini-api/docs/rate-limits"
                        )

                    # Otherwise, perform a short exponential backoff (cap to avoid long blocking)
                    sleep_sec = min(10, int(base_delay * (2 ** (attempt - 1))))

                    if attempt < max_attempts:
                        logging.warning(f"Gemini quota hit: attempt {attempt}/{max_attempts}, retrying in {sleep_sec}s")
                        time.sleep(sleep_sec)
                        continue
                    else:
                        # Final failure: raise a clearer exception to upper layers
                        raise Exception(
                            "Gemini API quota exhausted. Please check your Google Cloud billing and quota limits. "
                            f"Original error: {msg}"
                        )
                else:
                    # Non-quota error: re-raise immediately
                    raise

    def _build_image_stub_report(self, image_bytes: bytes, modality: str = 'skin', fallback: bool = False) -> str:
        """Create a simple, image-aware stub report so different images yield different outputs.

        Uses basic image statistics (average color, redness metric, darkness) to vary
        the returned conditions and confidences. Returns a JSON string.
        """
        try:
            img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
        except Exception:
            # If image cannot be parsed, return a minimal stub
            report = {
                "patient_id": "stub-unknown",
                "modality": modality or 'skin',
                "summary": "Could not analyze the image; invalid or corrupted image file.",
                "conditions": [],
                "visual_features": [],
                "severity_assessment": "unknown",
                "risk_level": "unknown",
                "medication_plan": [],
                "disclaimer": "This is a development stub report.",
                "source": "stub-invalid-image",
                "description": "Unable to generate description for invalid image.",
                "causes": [],
                "prevention": [],
                "tips": []
            }
            return json.dumps(report, indent=2)

        # Compute basic statistics
        pixels = list(img.getdata())
        num = len(pixels)
        avg_r = sum([p[0] for p in pixels]) / num
        avg_g = sum([p[1] for p in pixels]) / num
        avg_b = sum([p[2] for p in pixels]) / num
        redness = max(0.0, avg_r - avg_g)
        darkness = sum([(255 - ((p[0]+p[1]+p[2]) / 3)) for p in pixels]) / (num * 255)

        # Create a deterministic id from image bytes
        pid = hashlib.sha1(image_bytes).hexdigest()[:12]

        # Heuristics to pick likely conditions
        conditions = []
        visual = []
        severity = 'mild'
        risk = 'low'

        # Redness-based decision
        if redness > 10:
            visual.append('Erythema (redness)')
            conditions.append({"name": "Inflammatory dermatitis", "likelihood": "high", "confidence": round(min(0.95, 0.4 + redness/100), 2)})
        else:
            visual.append('No prominent diffuse redness')

        # Darkness/texture heuristics
        if darkness > 0.25:
            visual.append('Hyperpigmentation or crusting/dark areas')
            conditions.append({"name": "Post-inflammatory hyperpigmentation", "likelihood": "medium", "confidence": round(min(0.6, 0.2 + darkness), 2)})

        # Spot detection proxy: if green channel variance is high vs red
        # (quick proxy for speckled lesions)
        greens = [p[1] for p in pixels]
        import statistics
        try:
            g_var = statistics.pstdev(greens)
        except Exception:
            g_var = 0

        if g_var > 20:
            visual.append('Multiple small papules or speckled lesions')
            conditions.append({"name": "Papular dermatitis or insect bite reaction", "likelihood": "medium", "confidence": 0.35})

        # Fallback default conditions if none identified
        if not conditions:
            conditions = [
                {"name": "Atopic dermatitis (eczema)", "likelihood": "medium", "confidence": 0.5},
                {"name": "Contact dermatitis", "likelihood": "low", "confidence": 0.2}
            ]

        # Tweak severity if many concerning features
        if redness > 30 or darkness > 0.45 or len(conditions) >= 3:
            severity = 'moderate'
            risk = 'medium'

        # Compose medication_plan conservatively
        med_plan = [
            {"purpose": "Anti-inflammatory (short course)", "medication": "Topical 1% hydrocortisone", "dose": "Apply sparingly twice daily for up to 7 days"},
            {"purpose": "Skin barrier repair", "medication": "Fragrance-free emollient", "dose": "Apply twice daily"}
        ]

        report = {
            "patient_id": f"stub-{pid}",
            "modality": modality or 'skin',
            "summary": f"{conditions[0]['name'] if conditions else 'Unknown condition'} is a condition characterized by the visual features detected in this image (redness: {round(redness,1)}, darkness: {round(darkness,2)}).",
            "conditions": conditions,
            "visual_features": visual,
            "severity_assessment": severity,
            "risk_level": risk,
            "medication_plan": med_plan,
            "follow_up": "If symptoms worsen or fail to improve, consult a healthcare professional.",
            "disclaimer": "This is a development stub report and not a medical diagnosis.",
            "source": "fallback-stub" if fallback else "stub",
            "description": "A common inflammatory skin condition characterized by red, itchy, and dry skin. It often appears as patches on the hands, feet, ankles, wrists, neck, upper chest, eyelids, inside the bend of the elbows and knees, and in infants, the face and scalp.",
            "causes": ["Genetics", "Immune system activation", "Environmental triggers (soaps, detergents, stress)"],
            "prevention": ["Moisturize regularly", "Avoid harsh soaps", "Manage stress", "Wear soft fabrics"],
            "tips": ["Take short, warm (not hot) showers", "Pat skin dry instead of rubbing", "Use a humidifier in dry weather"]
        }
        return json.dumps(report, indent=2)

    def generate_text_response(self, user_message: str, chat_history: list = None) -> str:
        """Generate a text-only response from Gemini"""
        # Build conversation with system prompt and user message
        full_prompt = f"{Config.SYSTEM_PROMPT_TEXT}\n\n"

        if chat_history:
            for msg in chat_history[-6:]:
                role_name = "User" if msg.get("role") == "user" else "Assistant"
                full_prompt += f"{role_name}: {msg.get('content')}\n\n"

        full_prompt += f"User: {user_message}\n\nAssistant:"

        def call():
            return self.client.models.generate_content(model=self.model, contents=full_prompt)

        try:
            if self.stub_mode:
                # Return a canned response for development/testing
                return ("Possible conditions: Contact dermatitis, fungal infection.\n"
                        "Key features: Redness, scaling around edges.\n"
                        "Severity: Mild to moderate.\n"
                        "Recommended actions: Keep area clean, try OTC hydrocortisone, see a dermatologist if worsens.")

            response = self._execute_with_retries(call)
            return getattr(response, 'text', str(response))
        except Exception as e:
            msg = str(e)
            # If quota exhausted and auto-fallback enabled, return a safe stub response so UI can continue
            auto_fallback = os.getenv('GEMINI_AUTO_FALLBACK_STUB', '1') in ('1', 'true', 'True')
            if ('RESOURCE_EXHAUSTED' in msg or 'quota' in msg.lower()) and auto_fallback:
                logging.warning('Gemini quota error detected in text generation — falling back to local stub response')
                logging.warning('Gemini quota error detected in text generation — falling back to local stub response')
                
                # Keyword-based fallback responses
                msg_lower = user_message.lower()
                
                knowledge_base = {
                    "eczema": {
                        "name": "Eczema (Atopic Dermatitis)",
                        "info": "Eczema is a condition that makes your skin red and itchy. It's common in children but can occur at any age.",
                        "symptoms": "Dry skin, itching (especially at night), red to brownish-gray patches, small raised bumps.",
                        "treatment": "Moisturize regularly, use medicated creams (hydrocortisone), avoid triggers like harsh soaps or stress."
                    },
                    "acne": {
                        "name": "Acne",
                        "info": "Acne is a skin condition that occurs when your hair follicles become plugged with oil and dead skin cells.",
                        "symptoms": "Whiteheads, blackheads, tender bumps (papules), pimples (pustules), painful lumps.",
                        "treatment": "OTC creams with benzoyl peroxide or salicylic acid, prescription antibiotics, retinoids."
                    },
                    "psoriasis": {
                        "name": "Psoriasis",
                        "info": "Psoriasis is a skin disease that causes a rash with itchy, scaly patches, most commonly on the knees, elbows, trunk and scalp.",
                        "symptoms": "Red patches of skin covered with thick, silvery scales, dry/cracked skin, itching, burning or soreness.",
                        "treatment": "Topical corticosteroids, vitamin D analogues, light therapy, systemic medications."
                    },
                    "rosacea": {
                        "name": "Rosacea",
                        "info": "Rosacea is a common skin condition that causes blushing or flushing and visible blood vessels in your face.",
                        "symptoms": "Facial redness, swollen red bumps, eye problems, enlarged nose.",
                        "treatment": "Topical drugs (brimonidine), oral antibiotics, laser therapy, avoiding triggers (spicy food, alcohol)."
                    },
                    "melanoma": {
                        "name": "Melanoma",
                        "info": "Melanoma is the most serious type of skin cancer. It develops in the cells (melanocytes) that produce melanin.",
                        "symptoms": "A change in an existing mole, development of a new pigmented or unusual-looking growth on your skin.",
                        "treatment": "Surgery to remove the melanoma, immunotherapy, targeted therapy, radiation therapy, chemotherapy."
                    },
                    "conjunctivitis": {
                        "name": "Conjunctivitis (Pink Eye)",
                        "info": "Conjunctivitis is an inflammation or infection of the transparent membrane (conjunctiva) that lines your eyelid.",
                        "symptoms": "Redness, itchiness, gritty feeling, discharge that forms a crust at night.",
                        "treatment": "Artificial tears, cleaning eyelids with wet cloth, cold/warm compresses. Antibiotic drops if bacterial."
                    },
                    "cataracts": {
                        "name": "Cataracts",
                        "info": "A cataract is a clouding of the normally clear lens of the eye.",
                        "symptoms": "Clouded/blurred vision, increasing difficulty with vision at night, sensitivity to light and glare.",
                        "treatment": "Stronger lighting and eyeglasses can help initially. Surgery is the only effective treatment when vision is impaired."
                    }
                }

                for key, data in knowledge_base.items():
                    if key in msg_lower:
                        return (f"**{data['name']}**\n\n"
                                f"ℹ️ **Info**: {data['info']}\n"
                                f"🤒 **Symptoms**: {data['symptoms']}\n"
                                f"💊 **Treatment**: {data['treatment']}\n\n"
                                f"_(This is a simulated response based on keywords)_")

                return ("[FALLBACK-CHAT] I can currently only discuss specific skin and eye conditions in this offline mode.\n"
                        "Try asking about: **Eczema**, **Acne**, **Psoriasis**, **Rosacea**, **Melanoma**, **Conjunctivitis**, or **Cataracts**.")
            raise Exception(f"Error generating text response: {str(e)}")

    def _compute_image_metrics(self, image_bytes: bytes) -> dict:
        """Compute simple image metrics used for local stub heuristics.

        Returns a dict with mean R/G/B, redness score, brightness, and edge density.
        """
        img = Image.open(BytesIO(image_bytes)).convert('RGB')

        # Basic stats
        pixels = list(img.getdata())
        n = len(pixels)
        r_total = g_total = b_total = 0
        for (r, g, b) in pixels:
            r_total += r
            g_total += g
            b_total += b
        mean_r = r_total / n
        mean_g = g_total / n
        mean_b = b_total / n
        brightness = (mean_r + mean_g + mean_b) / 3.0
        redness = mean_r - mean_g

        # Edge density using FIND_EDGES filter
        edges = img.convert('L').filter(ImageFilter.FIND_EDGES)
        edge_pixels = list(edges.getdata())
        edge_thresh = 30
        edge_count = sum(1 for v in edge_pixels if v > edge_thresh)
        edge_density = edge_count / len(edge_pixels)

        return {
            'mean_r': mean_r,
            'mean_g': mean_g,
            'mean_b': mean_b,
            'brightness': brightness,
            'redness': redness,
            'edge_density': edge_density,
            'width': img.width,
            'height': img.height,
        }

    def _generate_local_stub_report(self, image_bytes: bytes, modality: str = 'skin') -> dict:
        """Generate a structured stub report that varies based on simple image features.

        This helps testing by producing different outputs for different images.
        """
        metrics = self._compute_image_metrics(image_bytes)

        redness = metrics['redness']
        edge_density = metrics['edge_density']
        brightness = metrics['brightness']

        # Heuristic scoring
        eczema_score = max(0.0, min(0.95, 0.5 + (redness / 100.0)))
        fungal_score = max(0.0, min(0.9, 0.1 + (edge_density * 2.0)))
        contact_score = max(0.0, min(0.6, 0.2 + ((brightness < 120) * 0.15)))

        # Normalize to sum <= 1 and produce confidences
        total = eczema_score + fungal_score + contact_score
        if total == 0:
            eczema_conf = 0.6
            contact_conf = 0.25
            fungal_conf = 0.15
        else:
            eczema_conf = round(eczema_score / total, 2)
            contact_conf = round(contact_score / total, 2)
            fungal_conf = round(fungal_score / total, 2)

        # Build report
        if modality and modality.lower() == 'eye':
            summary = "Findings suggest mild conjunctival injection; consider allergic vs viral conjunctivitis."
            conditions = [
                {"name": "Conjunctivitis (viral/allergic)", "likelihood": "high", "confidence": 0.7},
                {"name": "Blepharitis", "likelihood": "low", "confidence": 0.2}
            ]
            visual_features = ["Conjunctival redness", "Mild eyelid swelling"]
        else:
            summary = "(Fallback) Findings consistent with dermatitis vs superficial fungal infection depending on visual features."
            conditions = [
                {"name": "Atopic dermatitis (eczema)", "likelihood": "high", "confidence": eczema_conf},
                {"name": "Contact dermatitis", "likelihood": "medium", "confidence": contact_conf},
                {"name": "Superficial fungal infection", "likelihood": "low", "confidence": fungal_conf}
            ]
            visual_features = []
            if redness > 8:
                visual_features.append("Erythema (redness)")
            if edge_density > 0.06:
                visual_features.append("Scaling or texture change")
            if brightness < 80:
                visual_features.append("Hyperpigmentation / darker lesion areas")

        report = {
            "patient_id": "auto-stub-" + modality + "-" + str(int(time.time())),
            "modality": modality,
            "summary": summary,
            "conditions": conditions,
            "visual_features": visual_features,
            "severity_assessment": "mild",
            "risk_level": "low",
            "medication_plan": [
                {"purpose": "Anti-inflammatory (short course)", "medication": "Topical 1% hydrocortisone", "dose": "Apply sparingly twice daily for up to 7 days"},
                {"purpose": "Barrier repair", "medication": "Fragrance-free emollient", "dose": "Apply liberally twice daily"}
            ],
            "follow_up": "If no improvement in 1-2 weeks or if lesions worsen, see a clinician.",
            "disclaimer": "This is an automated stub report for development/testing and not a medical diagnosis.",
            "source": "stub-local",
            "description": summary,
            "causes": ["Allergens", "Irritants", "Infections (viral/bacterial/fungal)", "Genetics"],
            "prevention": ["Avoid known triggers", "Practice good hygiene", "Don't share personal items"],
            "tips": ["Keep the area clean", "Avoid scratching", "Use cool compresses for itching"]
        }
        return report

    def analyze_skin_image(self, image_bytes: bytes, user_message: str = None, modality: str = 'skin') -> str:
        """Analyze an image with Gemini Vision for a given modality (skin or eye)."""
        # pick prompt by modality
        if modality and modality.lower() == 'eye':
            analysis_prompt = getattr(Config, 'SYSTEM_PROMPT_IMAGE_EYE', None) or Config.SYSTEM_PROMPT_IMAGE
        else:
            analysis_prompt = getattr(Config, 'SYSTEM_PROMPT_IMAGE_SKIN', None) or Config.SYSTEM_PROMPT_IMAGE

        if user_message:
            analysis_prompt += f"\n\nUser's additional information: {user_message}"

        # Create image and text parts
        image_part = types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg")
        # Request a structured JSON output from the model for consistent parsing
        json_schema_instr = (
            "\n\nPlease return a JSON object with the following fields:\n"
            "- patient_id: string\n"
            "- modality: 'skin' | 'eye' | 'other'\n"
            "- summary: The name of the condition followed by a brief 1-sentence explanation of what it is.\n"
            "- conditions: list of {name, likelihood, confidence (0-1)}\n"
            "- visual_features: list of strings\n"
            "- severity_assessment: mild|moderate|severe\n"
            "- risk_level: low|medium|high\n"
            "- medication_plan: list of {purpose, medication, dose}\n"
            "- follow_up: text instructions\n"
            "- disclaimer: text\n"
            "- source: string (stub|gemini|fallback)\n"
            "- description: detailed explanation of the condition\n"
            "- causes: list of strings (why it occurs)\n"
            "- prevention: list of strings (how to prevent it)\n"
            "- tips: list of strings (general care tips)\n"
            "Only output the JSON object and nothing else.\n\n"
            "Example output (use this structure as a template):\n"
            "{\n"
            "  \"patient_id\": \"example-123\",\n"
            "  \"modality\": \"skin\",\n"
            "  \"summary\": \"Atopic dermatitis (eczema) is a condition that makes your skin red and itchy. It's common in children but can occur at any age.\",\n"
            "  \"conditions\": [ { \"name\": \"Atopic dermatitis\", \"likelihood\": \"high\", \"confidence\": 0.85 } ],\n"
            "  \"visual_features\": [\"Erythema\", \"Scaling at edges\"],\n"
            "  \"severity_assessment\": \"mild\",\n"
            "  \"risk_level\": \"low\",\n"
            "  \"medication_plan\": [ { \"purpose\": \"Anti-inflammatory\", \"medication\": \"Topical 1% hydrocortisone\", \"dose\": \"Apply twice daily for 7 days\" } ],\n"
            "  \"follow_up\": \"If no improvement in 1 week, see a clinician.\",\n"
            "  \"disclaimer\": \"This is an AI-generated report and not a medical diagnosis.\",\n"
            "  \"source\": \"gemini\",\n"
            "  \"description\": \"Atopic dermatitis (eczema) is a condition that makes your skin red and itchy.\",\n"
            "  \"causes\": [\"Immune system variation\", \"Genetics\", \"Environmental factors\"],\n"
            "  \"prevention\": [\"Moisturize daily\", \"Use gentle soaps\"],\n"
            "  \"tips\": [\"Avoid scratching\", \"Wear cool, smooth-textured clothing\"]\n"
            "}\n"
        )
        text_part = types.Part(text=analysis_prompt + json_schema_instr)

        def call():
            return self.client.models.generate_content(
                model=self.model,
                contents=[
                    types.Content(role="user", parts=[image_part, text_part])
                ]
            )

        try:
            if self.stub_mode:
                    # Generate a dynamic stub report based on simple image statistics so different images produce different results
                    return self._build_image_stub_report(image_bytes, modality, fallback=False)
            response = self._execute_with_retries(call)
            resp_text = getattr(response, 'text', str(response))
            # Try to parse as JSON; if successful, return the compact JSON string
            try:
                parsed = json.loads(resp_text)
                return json.dumps(parsed, indent=2)
            except Exception:
                # If parsing fails, return raw text so UI can still show something
                return resp_text
        except Exception as e:
            msg = str(e)
            auto_fallback = os.getenv('GEMINI_AUTO_FALLBACK_STUB', '1') in ('1', 'true', 'True')
            if ('RESOURCE_EXHAUSTED' in msg or 'quota' in msg.lower()) and auto_fallback:
                logging.warning('Gemini quota error detected during image analysis — returning local stub report as fallback')
                # Build a fallback stub report (same structure as in stub_mode), then annotate it
                if modality and modality.lower() == 'eye':
                    fallback_report = {
                        "patient_id": "fallback-stub-eye-0001",
                        "modality": "eye",
                        "summary": "Conjunctivitis (viral/allergic) is an inflammation or infection of the transparent membrane (conjunctiva) that lines your eyelid and covers the white part of your eyeball.",
                        "conditions": [
                            {"name": "Conjunctivitis (viral/allergic)", "likelihood": "high", "confidence": 0.7},
                            {"name": "Blepharitis", "likelihood": "low", "confidence": 0.2}
                        ],
                        "visual_features": ["Conjunctival redness", "Mild eyelid swelling"],
                        "severity_assessment": "mild",
                        "risk_level": "low",
                        "medication_plan": [
                            {"purpose": "Hygiene", "medication": "Warm compresses", "dose": "3 times daily"},
                            {"purpose": "If allergic", "medication": "Cool compresses and antihistamine drops (OTC)", "dose": "as directed"}
                        ],
                        "follow_up": "If vision changes, severe pain, or purulent discharge develop, seek ophthalmic care immediately.",
                        "disclaimer": "This is a fallback stub report and not a medical diagnosis.",
                        "source": "fallback-stub-due-to-quota",
                        "description": "Conjunctivitis is an inflammation or infection of the transparent membrane (conjunctiva) that lines your eyelid and covers the white part of your eyeball.",
                        "causes": ["Viruses", "Bacteria", "Allergies", "Chemical splash", "Foreign object in the eye"],
                        "prevention": ["Wash hands often", "Avoid touching eyes", "Use clean towels", "Throw away old eye cosmetics"],
                        "tips": ["Stop wearing contact lenses until cured", "Apply cool compresses", "Avoid sharing eye drops"]
                    }
                else:
                    fallback_report = {
                        "patient_id": "fallback-stub-0001",
                        "modality": "skin",
                        "summary": "Atopic dermatitis (eczema) is a condition that makes your skin red and itchy. It's common in children but can occur at any age.",
                        "conditions": [
                            {"name": "Atopic dermatitis (eczema)", "likelihood": "high", "confidence": 0.78},
                            {"name": "Contact dermatitis", "likelihood": "medium", "confidence": 0.15},
                            {"name": "Superficial fungal infection", "likelihood": "low", "confidence": 0.07}
                        ],
                        "visual_features": ["Erythema (redness)", "Small papules and excoriation", "Mild scaling at lesion edges"],
                        "severity_assessment": "mild",
                        "risk_level": "low",
                        "medication_plan": [
                            {"purpose": "Anti-inflammatory (short course)", "medication": "Topical 1% hydrocortisone", "dose": "Apply sparingly to affected area twice daily for up to 7 days"},
                            {"purpose": "Skin barrier repair", "medication": "Emollient moisturizer (fragrance-free)", "dose": "Apply liberally twice daily and after washing"},
                            {"purpose": "If secondary infection suspected", "medication": "Topical antifungal (e.g., clotrimazole) OR topical antibiotic if bacterial infection suspected", "dose": "Follow packaging or local prescribing guidance"}
                        ],
                        "follow_up": "If no improvement in 1-2 weeks or if lesions worsen/bleed/fever develops, see a dermatologist or primary care physician promptly.",
                        "disclaimer": "This is a fallback stub report and not a medical diagnosis.",
                        "source": "fallback-stub-due-to-quota",
                        "description": "Atopic dermatitis (eczema) is a condition that makes your skin red and itchy. It's common in children but can occur at any age.",
                        "causes": ["Immune system variation", "Genetics", "Environmental factors", "Stress"],
                        "prevention": ["Moisturize skin at least twice a day", "Identify and avoid triggers", "Take shorter baths or showers"],
                        "tips": ["Use gentle, non-soap cleansers", "Dry yourself carefully", "Wear comfortable clothing"]
                    }
                fallback_report['note'] = 'This report was generated locally because the Gemini API quota was exhausted.'
                return json.dumps(fallback_report, indent=2)
            # Surface a user-friendly message while preserving original details
            raise Exception(f"Error analyzing image: {str(e)}")

    def extract_condition_keywords(self, analysis_text: str) -> list:
        """Extract key medical terms from the analysis for hospital search"""
        extraction_prompt = (
            "From the following skin condition analysis, extract the main medical condition names "
            "or keywords that could be used to find relevant medical specialists. Return only the "
            "condition names as a comma-separated list, nothing else.\n\n"
            f"Analysis: {analysis_text}"
        )

        def call():
            return self.client.models.generate_content(model=self.model, contents=extraction_prompt)

        try:
            if self.stub_mode:
                return ["dermatology", "eczema"]

            response = self._execute_with_retries(call)
            keywords = [k.strip() for k in getattr(response, 'text', str(response)).split(",")]
            return keywords[:3]
        except Exception:
            # Fallback keywords if extraction fails
            return ["dermatology", "skin condition"]

    def classify_image(self, image_bytes: bytes) -> str:
        """Classify image as 'skin', 'eye', or 'other'."""
        prompt = (
            "Analyze this image and classify it into exactly one of these three categories:\n"
            "1. 'skin' - if it shows a skin condition, rash, mole, or dermatological issue (excluding eyes).\n"
            "2. 'eye' - if it shows an eye, eye condition, eyelid, or ophthalmological issue.\n"
            "3. 'other' - if it is anything else (e.g., objects, landscapes, animals, documents, etc.).\n\n"
            "Return ONLY the category name (skin, eye, or other) in lowercase. Do not add any punctuation or explanation."
        )

        image_part = types.Part.from_bytes(data=image_bytes, mime_type="image/jpeg")
        text_part = types.Part(text=prompt)

        def call():
            return self.client.models.generate_content(
                model=self.model,
                contents=[
                    types.Content(role="user", parts=[image_part, text_part])
                ]
            )

        try:
            if self.stub_mode:
                # Use the same fallback heuristics in stub mode
                return self._detect_eye_from_image_analysis(image_bytes)

            response = self._execute_with_retries(call)
            result = getattr(response, 'text', str(response)).strip().lower()
            
            # Clean up result just in case
            # Prioritize 'eye' if it appears, as skin models often misclassify eyes as skin
            if 'eye' in result: return 'eye'
            if 'skin' in result: return 'skin'
            if 'other' in result: return 'other'
            
            # If exact match failed, try to infer
            if any(x in result for x in ['ocular', 'vision', 'pupil', 'iris', 'sclera']):
                return 'eye'
            if any(x in result for x in ['derm', 'rash', 'lesion', 'mole']):
                return 'skin'
                
            return 'other'
            
        except Exception as e:
            logging.error(f"Classification error: {str(e)}")
            # Use fallback heuristics instead of defaulting to 'skin'
            logging.warning("API classification failed, using fallback image analysis heuristics")
            try:
                return self._detect_eye_from_image_analysis(image_bytes)
            except Exception as fallback_error:
                logging.error(f"Fallback classification also failed: {str(fallback_error)}")
                # Only return 'skin' as last resort
                return "skin"

    def _detect_eye_from_image_analysis(self, image_bytes: bytes) -> str:
        """Detect if image contains an eye using image analysis heuristics.
        
        Returns 'eye' if eye detected, 'skin' otherwise.
        This is used as a fallback when API is unavailable or in stub mode.
        """
        try:
            from io import BytesIO
            import math

            img = Image.open(BytesIO(image_bytes)).convert('L')
            # Resize to fixed width for analysis speed
            W = 256
            h = max(1, int(img.height * (W / max(1, img.width))))
            img_small = img.resize((W, h))
            pix = img_small.load()

            # Helper to safely get intensity as integer 0..255
            def get_intensity(px, py):
                try:
                    v = pix[px, py]
                except Exception:
                    try:
                        v = img_small.getpixel((px, py))
                    except Exception:
                        return 255
                # Protect against None
                if v is None:
                    return 255
                # If tuple (e.g., RGB), convert to luminance using available components
                if isinstance(v, (tuple, list)):
                    try:
                        comps = [c for c in v if c is not None]
                        if not comps:
                            return 255
                        return int(sum(comps) / len(comps))
                    except Exception:
                        try:
                            return int(v[0])
                        except Exception:
                            return 255
                # Else assume scalar numeric
                try:
                    return int(float(v))
                except Exception:
                    return 255

            # Thresholds - Relaxed for cataracts (lighter pupils) and varying lighting
            dark_thresh = 160   # pupil/dark area (increased to capture iris/pupil complex)
            bright_thresh = 140  # sclera/bright area (decreased to catch off-white/shadowed sclera)

            width, height = img_small.size

            # Find dark pixels map and bounding box
            dark_min_x = width
            dark_min_y = height
            dark_max_x = 0
            dark_max_y = 0
            dark_count = 0
            for y in range(height):
                for x in range(width):
                    if get_intensity(x, y) < dark_thresh:
                        dark_count += 1
                        if x < dark_min_x:
                            dark_min_x = x
                        if y < dark_min_y:
                            dark_min_y = y
                        if x > dark_max_x:
                            dark_max_x = x
                        if y > dark_max_y:
                            dark_max_y = y

            if dark_count == 0:
                return 'skin'

            # Dark blob bbox size
            bbox_w = max(1, dark_max_x - dark_min_x + 1)
            bbox_h = max(1, dark_max_y - dark_min_y + 1)

            # Proportion of dark pixels relative to image
            dark_prop = dark_count / (width * height)

            # Rough circularity: dark_count / area_of_circle_with_radius = dark_count / (pi*(r^2))
            r = max(bbox_w, bbox_h) / 2.0
            circle_area = math.pi * (r ** 2) if r > 0 else 1
            circularity = (dark_count / circle_area)

            # Check location: pupil usually near center horizontally
            center_x = width / 2.0
            dark_center_x = (dark_min_x + dark_max_x) / 2.0
            center_offset = abs(dark_center_x - center_x) / width

            # Check surrounding brightness (sclera) by sampling ring around bbox
            bright_count = 0
            sample_count = 0
            ring_pad = 6
            x0 = max(0, dark_min_x - ring_pad)
            y0 = max(0, dark_min_y - ring_pad)
            x1 = min(width - 1, dark_max_x + ring_pad)
            y1 = min(height - 1, dark_max_y + ring_pad)
            for yy in range(y0, y1 + 1):
                for xx in range(x0, x1 + 1):
                    # only consider ring area (exclude inner dark bbox)
                    if xx >= dark_min_x and xx <= dark_max_x and yy >= dark_min_y and yy <= dark_max_y:
                        continue
                    sample_count += 1
                    if get_intensity(xx, yy) > bright_thresh:
                        bright_count += 1
            bright_prop = (bright_count / sample_count) if sample_count > 0 else 0

            # Decision heuristics
            # Eye if: small-ish dark blob (not too large), reasonably circular, near center, and surrounding bright sclera
            # Relaxed constraints:
            # - dark_prop: 0.0005 to 0.20 (allow larger pupils/iris)
            # - circularity: > 0.03 (allow more irregular shapes)
            # - center_offset: < 0.35 (allow slightly off-center)
            # - bright_prop: > 0.02 (allow less visible sclera)
            if (dark_prop > 0.0005 and dark_prop < 0.20 and circularity > 0.03 and center_offset < 0.35 and bright_prop > 0.02):
                return 'eye'
            return 'skin'
        except Exception:
            return 'skin'


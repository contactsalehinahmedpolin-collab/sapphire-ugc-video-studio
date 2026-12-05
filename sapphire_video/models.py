"""Versioned, fail-closed public input contracts. No provider credentials here."""
import math
import re
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator, field_validator


class Model(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)


SLOTS = {'hook', 'product', 'benefit', 'cta'}
PRESETS = {'meta': (1080, 1920), 'amazon': (1920, 1080)}
NEUTRAL_HOOKS = ['Make room for your daily routine.', 'A closer look at your routine.',
                 'Keep your routine simple.', 'Meet your next daily ritual.', 'Your routine, considered.']
CTAS = ['Shop on Amazon.', 'Explore on Amazon.', 'See product details on Amazon.', 'Learn more.']
DISCLOSURE = 'AI-generated creative. Not a customer testimonial.'


class Scene(Model):
    start: float = Field(ge=0)
    duration: float = Field(gt=0, le=60)
    slot: Literal['hook', 'product', 'benefit', 'cta']
    visual: str = Field(min_length=1, max_length=500)
    reference_caption: str = Field(default='', max_length=2000)
    reference_voiceover: str = Field(default='', max_length=4000)
    actor: str = Field(default='No actor', max_length=300)


class Template(Model):
    version: Literal[1] = 1
    name: str = Field(min_length=1, max_length=100)
    duration: float = Field(gt=0, le=60)
    scenes: list[Scene] = Field(min_length=4, max_length=20)
    analysis_notes: str = Field(default='', max_length=4000)

    @model_validator(mode='after')
    def timeline(self):
        end = 0.0
        for scene in self.scenes:
            if abs(scene.start - end) > .02:
                raise ValueError('Scenes must be ordered, contiguous and non-overlapping')
            end = scene.start + scene.duration
        if abs(end - self.duration) > .02:
            raise ValueError('Scene timeline must equal template duration')
        if {s.slot for s in self.scenes} != SLOTS:
            raise ValueError('Template requires hook, product, benefit and cta slots')
        if self.scenes[0].slot != 'hook' or self.scenes[0].duration > 2:
            raise ValueError('First scene must be a hook lasting at most 2 seconds')
        if self.scenes[-1].slot != 'cta':
            raise ValueError('Last scene must be a CTA')
        return self


class Brand(Model):
    background: str = '#102B32'
    foreground: str = '#FFFFFF'
    accent: str = '#B8E6CF'
    font: str
    logo: str

    @field_validator('background', 'foreground', 'accent')
    @classmethod
    def color(cls, value):
        if not re.fullmatch(r'#[0-9a-fA-F]{6}', value):
            raise ValueError('Use a six-digit hex color')
        return value


class Product(Model):
    name: str = Field(min_length=1, max_length=60)
    images: list[str] = Field(min_length=1, max_length=8)
    amazon_url: str
    approved_claims: list[str] = Field(min_length=1, max_length=20)
    brand: Brand

    @field_validator('amazon_url')
    @classmethod
    def amazon(cls, value):
        from urllib.parse import urlsplit
        u = urlsplit(value)
        if u.scheme != 'https' or u.hostname not in ('amazon.com', 'www.amazon.com') or not u.path.startswith('/dp/') or u.query or u.fragment:
            raise ValueError('Use a canonical https://www.amazon.com/dp/ASIN URL without tracking')
        return value

    @field_validator('approved_claims')
    @classmethod
    def claims(cls, values):
        if any(not v.strip() or len(v) > 180 for v in values) or len(set(values)) != len(values):
            raise ValueError('Claims must be distinct, nonempty, and at most 180 characters')
        return values


class Avatar(Model):
    id: str = Field(pattern=r'^[a-z0-9_-]{1,40}$')
    description: str = Field(min_length=1, max_length=300)


class Matrix(Model):
    hooks: list[str] = Field(min_length=1, max_length=30)
    angles: list[str] = Field(min_length=1, max_length=20, description='Exact approved claim strings')
    avatars: list[Avatar] = Field(min_length=1, max_length=20)
    ctas: list[str] = Field(min_length=1, max_length=10)

    @model_validator(mode='after')
    def unique(self):
        for values in (self.hooks, self.angles, self.ctas, [a.id for a in self.avatars]):
            if len(set(values)) != len(values):
                raise ValueError('Matrix axes must contain unique values')
        return self


class Rates(Model):
    """Operator-supplied USD rates, not vendor billing promises."""
    video_per_second: float = Field(default=0, ge=0)
    voice_per_1000_characters: float = Field(default=0, ge=0)
    llm_per_analysis: float = Field(default=0, ge=0)
    configured: bool = False

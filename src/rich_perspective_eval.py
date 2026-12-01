"""A controlled downstream task, separate from biography generation and editing."""
import copy

from rich_context import project_components
from rich_pipeline import base_context

VERSION = 'same-source-perspective-0.1'
ARMS = ('demographics', 'statistics', 'biography')
SYSTEM = '''Du deltar i ett test av syntetiska personer. Skriv ett tänkt intervjusvar
från den fiktiva personen i underlaget, i första person och på naturlig svenska.
Detta är inte en verklig intervju eller ett vittnesmål. Utgå från personens frysta
ålder och liv; flytta inte fram tidslinjen till dagens datum.

Källbeskrivningen anger sakförhållandena för tjänsten i Lund. Frågan om personens
närmaste bibliotek är hypotetisk. Påstå inte att personen har besökt biblioteket
i Lund eller att samma regler redan gäller där personen bor. Håll källfakta och
personens tänkta åsikter åtskilda. En farhåga får uttryckas som en farhåga.

Tilldelade uppgifter gäller med sina betydelser och tidsgränser. När en biografi
finns är den ytterligare fiktivt sammanhang, inte en källa som kan ändra de
statistiska uppgifterna. Nya betydande familjeuppgifter, diagnoser eller
livshändelser ska inte uppfinnas för svarets skull. Ett yrke, en ålder eller en
personlighetspoäng bestämmer inte personens åsikt. Tendenser är inte diagnoser.

Besvara frågan som personen skulle kunna göra i ett samtal. Välj själv vad som
spelar roll; personen får vara ointresserad, positiv, tveksam eller ha blandade
synpunkter. Gör ingen genomgång av underlaget eller personlighetsanalys. Skriv
ungefär 80–160 ord, utan särskild inledning om att du spelar en roll. Svara endast
med JSON i formen {"svar":"personens sammanhängande svar"}.'''
QUESTION = ('Om ditt närmaste bibliotek erbjöd samma slags meröppet, vad skulle '
            'det betyda för dig? Berätta hur du skulle kunna använda det, eller '
            'varför det inte skulle spela någon större roll, och vad du skulle '
            'vilja fråga biblioteket om.')


def payload(profile, source, arm):
    if arm not in ARMS:
        raise ValueError('Unknown perspective condition')
    base = profile['base']
    minimal = {k:base.get(k) for k in ('name','age','sex','marital_status',
        'education_level','occupation','occupation_code','employment_status','kommun','lan')}
    minimal['reference_year'] = base['grounded_dossier']['population_reference_year']
    minimal['employment_note'] = 'null means not established, not unemployed or retired'
    result = {'kalla':copy.deepcopy(source),'fraga':QUESTION,'person':minimal}
    if arm != 'demographics':
        result['person'] = base_context(base, precise=True)
        result['statistiska_uppgifter'] = project_components(profile['selected_components'],
            base['grounded_dossier']['population_reference_year'], precise=True, scope_clarifications=True)
    if arm == 'biography':
        result['biografi'] = {k:copy.deepcopy(profile[k]) for k in
            ('texts','skills_and_expertise_list','hobbies_and_interests_list')}
    return result


def validate(result):
    if not isinstance(result, dict) or set(result) != {'svar'} or not isinstance(result['svar'], str):
        return ['Expected exactly a JSON object with a svar string']
    if not 40 <= len(result['svar'].split()) <= 250:
        return ['Answer must be 40–250 words; no automatic literary judgment']
    return []

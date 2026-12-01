"""Research-only explicit permission to originate compatible everyday fiction."""
import copy

VERSION = 'everyday-fiction-scope-0.1'
KEY = 'utrymme_for_vardagsfiktion'
SCOPE = """Du skriver en fiktiv människas liv. Vardagsfiktionen behöver inte redan finnas i en livsanteckning. Här får du själv tillföra konkretion, inte bara skriva om det som redan föreslagits.

Källornas avgränsningar anger vad statistiken fastställer. Att ett aktivitetsmått inte anger en favorit, ett motiv eller ett sätt att göra något betyder att detta inte är ett statistiskt faktum. Du får ändå välja förenliga vardagsdetaljer som författarens fiktion. Behåll aktiviteten och dess frekvens, men utveckla hur den går till och hur personen och andra människor deltar. Ett enstaka tillfälle behöver inte göras till en återkommande vana.

Du får bland annat välja vanliga matpreferenser och tillagningssätt, vad personen uppskattar eller retar sig på i en vardagssituation, mindre handgrepp, repliker och gensvar, och hur ett umgänge med redan etablerade personer går till. Följ det som passar just denna människa och textens innehåll; exemplen är möjligheter, inte ämnen att täcka. Du behöver inte motivera varje sådan detalj som en god egenskap, återhämtning eller följd av personligheten. Det tillagda får vara roligt, tråkigt, varmt, irriterat eller odramatiskt utan en särskild förklaring.

Detta utrymme ändrar inga givna uppgifter eller måttens betydelse. Det omfattar inte nya diagnoser, brott, ekonomiska resurser, familjemedlemmar, barnantal, identiteter, trosuppfattningar, utbildningar, yrken eller större livshändelser. Även etablerad historia, relationer och uttryckliga nej-svar gäller. En källa som lämnar diagnos eller påverkan okänd ger varken ett positivt besked eller ett friskintyg. Bevara perioder och frekvensgränser. Beskriv vardagsfiktionen som del av personporträttet; kommentera inte i biografin att du har hittat på den."""


def payload(full):
    if not isinstance(full, dict) or KEY in full:
        raise ValueError('Expected an original writer payload without a fiction-scope override')
    required = {'berattelsematerial','prioriterade_uppgifter','givna_forhallanden','statistiska_ramar'}
    if not required <= set(full):
        raise ValueError('Missing life, selection or statistical foundation')
    return {**copy.deepcopy(full),KEY:SCOPE}

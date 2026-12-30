"""A few entries of Wikivoyage's page about Alexandria, saved so that the
recording of the trip planner is the same every time.

Shortened from https://en.wikivoyage.org/wiki/Alexandria, by its authors,
under CC BY-SA 4.0. The site itself reads the live guide.
"""
ENTRIES = [
    ("see", "Citadel of Qaitbay", "Ras el-Tin", 31.213, 29.8852,
     "Fortress of 1477 on the tip of the harbour, built with the stones of "
     "the ruined lighthouse.", "EGP 150", "Daily 9AM-8PM"),
    ("see", "Bibliotheca Alexandrina", "Shatby", 31.208889, 29.909167,
     "A huge modern library where the ancient one stood, with museums and a "
     "planetarium.", "EGP 150", "Sun-Thu 9:30AM-5PM, Sat 10AM-2PM"),
    ("see", "Catacombs of Kom el Shoqafa", "Karmouz", 31.186944, 29.904722,
     "Burial chambers on three levels, down a spiral stairway, from the 2nd "
     "century.", "EGP 150", "Daily 9AM-4PM"),
    ("see", "Kom el-Dikka", "Raml", 31.194612, 29.904097,
     "The only Roman amphitheatre in Egypt, with marble rows and fine "
     "mosaics nearby.", "EGP 150", "Daily"),
    ("see", "El-Mursi Abul-Abbas Mosque", "Anfoushi", 31.205609, 29.882246,
     "Mosque of 1775 over the tomb of a Sufi saint, with a minaret of 73 "
     "metres.", "", ""),
    ("do", "Double decker bus ride along the Corniche", "Anfoushi",
     31.208812, 29.882288, "A red bus follows the sea past restaurants, "
     "markets and old sights.", "EGP 25", ""),
    ("do", "Montazah Royal Gardens", "El Montazah", 31.2845, 30.0187,
     "Large landscaped gardens on the shore, close to the beaches.", "",
     ""),
    ("eat", "Gad", "Raml", None, None,
     "A busy chain for fuul and falafel, found all over Egypt.", "", ""),
    ("eat", "Shabaan Fish Restaurant", "Mansheya", None, None,
     "A seafood restaurant where the fish is priced by the kilo.", "", ""),
    ("eat", "Chez Gaby au Ritrovo", "Raml", None, None,
     "Pizza and pasta, open from the afternoon until midnight.", "",
     "Tue-Sun 2PM-midnight"),
]


def page(title):
    """Returns the saved entries the way the guide's own page has them."""
    if title != "Alexandria":
        return None
    return title, "\n".join(
        "* {{%s | name=%s | address=%s | lat=%s | long=%s | price=%s "
        "| hours=%s | content=%s}}" % (
            kind, name, area, lat or "", long or "", price, hours, about)
        for kind, name, area, lat, long, about, price, hours in ENTRIES)

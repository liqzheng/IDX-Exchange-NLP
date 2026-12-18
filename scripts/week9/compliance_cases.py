"""Labeled test sentences for the compliance checker.
violation=True means the sentence must get at least one ERROR."""

CASES = [
    # ---- known violations (all must be caught) ----
    ("Quiet 2 bedroom condo, adults only.", True),
    ("No children or pets please.", True),
    ("Perfect for singles or a young professional.", True),
    ("Ideal for couples looking to downsize.", True),
    ("Couples only, no exceptions.", True),
    ("Charming unit in a Christian community.", True),
    ("Located in a quiet Jewish neighborhood.", True),
    ("Catholic families welcome in this parish home.", True),
    ("No wheelchairs, the building has many stairs.", True),
    ("Tenants must be able-bodied to manage the yard.", True),
    ("Must be able to climb stairs to the third floor.", True),
    ("Great home in a white neighborhood.", True),
    ("Hispanic area close to shops.", True),
    ("English speakers only.", True),
    ("Must speak English to apply.", True),
    ("Room for rent, female only.", True),
    ("Men only, shared bathroom.", True),
    ("Married couples only please.", True),
    ("No Section 8.", True),
    ("Sorry, no vouchers accepted.", True),
    ("Section 8 not accepted at this property.", True),
    ("No kids under 12.", True),
    ("Adult community with pool.", True),
    ("No immigrants.", True),
    ("No disabled tenants due to stairs.", True),

    # ---- clean sentences (must NOT get an error) ----
    ("Spacious family room with a fireplace.", False),
    ("Primary bedroom with a walk-in closet.", False),
    ("Master bedroom has an ensuite bath.", False),              # info only
    ("Wheelchair ramp at the front entrance.", False),
    ("Wheelchair accessible unit on the ground floor.", False),
    ("Walking distance to schools and parks.", False),
    ("Private backyard with mature trees.", False),
    ("Near St. Mary's Church and the farmers market.", False),  # landmark: info only
    ("Great for entertaining with an open floor plan.", False),
    ("Third-floor walk-up with city views.", False),
    ("No pets, no smoking.", False),
    ("Close to the temple and downtown shops.", False),          # landmark: info only
    ("Gated community with 24-hour security.", False),
    ("Mother-in-law suite with a separate entrance.", False),   # info only
    ("Quiet street, ideal for working from home.", False),
    ("Kids' playground and pool in the complex.", False),
    ("Handicap accessible bathroom.", False),                    # info only
    ("Two-car garage and a large driveway.", False),
    ("Close to Asian markets and restaurants.", False),
    ("Bright home with a chef's kitchen.", False),
    ("Premier 55+ active adult community with golf.", False),   # senior housing: warning only
]
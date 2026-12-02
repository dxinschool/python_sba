import sqlite3

with open("db2.sql", encoding="utf-8") as file:
    schema = file.read()

db = sqlite3.connect(":memory:")
db.execute("PRAGMA foreign_keys = ON")
db.executescript(schema)

print("Database built from db2.sql\n")

score = {"pass": 0, "fail": 0}


def check(name, ok, detail):
    if ok:
        score["pass"] += 1
        print(f"PASS  {name}  ({detail})")
    else:
        score["fail"] += 1
        print(f"FAIL  {name}  ({detail})")


def number(sql):
    row = db.execute(sql).fetchone()
    return row[0]


def must_fail(name, sql):
    try:
        db.execute(sql)
    except sqlite3.IntegrityError as error:
        check(name, True, str(error))
    else:
        check(name, False, "database accepted it")
check("1. election exists",
      number("SELECT COUNT(*) FROM elections") == 1,
      "expected 1 election")
check("2. students seeded",
      number("SELECT COUNT(*) FROM students") == 8,
      "expected 8 students")
check("3. candidates seeded",
      number("SELECT COUNT(*) FROM candidates") == 3,
      "expected 3 candidates")
check("4. members seeded",
      number("SELECT COUNT(*) FROM members") == 6,
      "expected 6 members")
check("5. candidates in election 1",
      number("SELECT COUNT(*) FROM candidates WHERE eid = 1") == 3,
      "expected 3 candidates")

joined = number("SELECT COUNT(*) FROM elections e JOIN candidates c ON c.eid = e.eid")
check("6. election joins to candidates", joined == 3, f"found {joined}")

must_fail("7. duplicate student ID",
          "INSERT INTO students (sid, sname) VALUES ('SBA-2401', 'Duplicate');")
must_fail("8. member with bad candidate ID",
          "INSERT INTO members (cid, mname, position) VALUES (999, 'Nobody', 'Helper');")

# Add a ballot and one real vote before testing a repeated rank
db.execute("INSERT INTO ballots (voter_sid) VALUES ('SBA-2401');")
db.execute("INSERT INTO votes (voter_sid, candidate_cid, preference) VALUES ('SBA-2401', 1, 1);")
must_fail("9. same rank used twice",
          "INSERT INTO votes (voter_sid, candidate_cid, preference) VALUES ('SBA-2401', 2, 1);")

db.execute("INSERT INTO ballots (voter_sid) VALUES ('SBA-2402');")
must_fail("10. rank below 1",
          "INSERT INTO votes (voter_sid, candidate_cid, preference) VALUES ('SBA-2402', 1, 0);")

print("\nThe Task 2 change")
settings = number("SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name='settings'")
check("11. settings table removed", settings == 0, f"found {settings}")

columns = []
for row in db.execute("PRAGMA table_info(students)"):
    columns.append(row[1])
check("12. section column removed", "section" not in columns, f"columns: {columns}")

db.execute("INSERT INTO elections (eid, title, deadline, voting_enabled) VALUES (2, 'SBA Election 2027', '2028-12-31T23:59:59', 1)")
db.execute("UPDATE candidates SET eid = 2 WHERE cid = 3")
first = number("SELECT COUNT(*) FROM candidates WHERE eid = 1")
second = number("SELECT COUNT(*) FROM candidates WHERE eid = 2")
check("13. two elections can coexist",
      first == 2 and second == 1,
      f"election 1 has {first}, election 2 has {second}")

print(f"\n{score['pass']} passed, {score['fail']} failed")
db.close()

if score["fail"] > 0:
    raise SystemExit(1)

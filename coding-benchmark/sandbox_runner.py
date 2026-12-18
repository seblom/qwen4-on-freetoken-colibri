"""Trusted runner mounted read-only in the isolated container; oracle remains on host."""
import importlib.util,importlib.machinery,json,sqlite3,sys,ast,subprocess
mode,filename=sys.argv[1:3]
if mode=='syntax':
    ast.parse(open(filename).read()); print('syntax ok');sys.exit(0)
case=json.load(sys.stdin)
if mode=='python':
    spec=importlib.util.spec_from_loader('candidate',importlib.machinery.SourceFileLoader('candidate',filename)); module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    print(json.dumps(module.solve(case),ensure_ascii=False,allow_nan=False))
elif mode=='sql':
    db=sqlite3.connect(':memory:');db.executescript(case['schema'])
    for table,rows in case['rows'].items():
        if rows:db.executemany(f'INSERT INTO {table} VALUES ({",".join("?" for _ in rows[0])})',rows)
    db.set_authorizer(lambda op,*args: sqlite3.SQLITE_OK if op in (sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION,sqlite3.SQLITE_RECURSIVE) else sqlite3.SQLITE_DENY)
    print(json.dumps(db.execute(open(filename).read()).fetchall(),ensure_ascii=False))

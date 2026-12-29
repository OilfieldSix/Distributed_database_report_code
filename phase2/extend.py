"""Apply the coursework change to the detached SQLancer worktree only."""
from pathlib import Path
from subprocess import check_output
base = Path.home() / 'sqlancer-arrays'
assert check_output(['git','-C',str(base),'rev-parse','HEAD'],text=True).strip()=='a513c87781ed879e5aae6bc78f8b6c6056bd7a99'
pg=base/'src/sqlancer/postgres'
def change(file, old, new):
    path=pg/file
    s=path.read_text()
    if new in s:return
    assert s.count(old)==1,old
    path.write_text(s.replace(old,new))
change('PostgresOptions.java','    public boolean allowBulkInsert;', '''    public boolean allowBulkInsert;

    @Parameter(names = "--array-percent", description = "Percent of eligible WHERE/NoREC predicates using arrays")
    public int arrayPercent;''')
change('gen/PostgresExpressionGenerator.java','    private final int maxDepth;', '''    private final int maxDepth;

    private final PostgresArrayPredicates arrays = new PostgresArrayPredicates();

    public PostgresArrayPredicates getArrays() {
        return arrays;
    }''')
change('gen/PostgresExpressionGenerator.java','''    public PostgresExpression generateBooleanExpression() {
        return generateExpression(PostgresDataType.BOOLEAN);''','''    public PostgresExpression generateBooleanExpression() {
        int rate = globalState.getDbmsSpecificOptions().arrayPercent;
        if (rate > 0) {
            PostgresExpression alternative = arrays.generate(r, filterColumns(PostgresDataType.INT), rate);
            if (alternative != null) {
                return alternative;
            }
        }
        return generateExpression(PostgresDataType.BOOLEAN);''')
for kind,errors in [('NoRECOracle','errors'),('TLPWhereOracle','expectedErrors')]:
    change('PostgresOracleFactory.java', f'            return new {kind}<>(globalState, gen, {errors});',
           f'''            TestOracle<PostgresGlobalState> oracle = new {kind}<>(globalState, gen, {errors});
            return gen.getArrays().track(oracle, globalState.getDbmsSpecificOptions().arrayPercent);''')
target=pg/'gen/PostgresArrayPredicates.java'
target.write_bytes(Path(__file__).with_name(target.name).read_bytes())


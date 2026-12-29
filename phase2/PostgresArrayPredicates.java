package sqlancer.postgres.gen;

import java.util.List;
import java.util.StringJoiner;
import java.util.concurrent.atomic.AtomicLong;

import sqlancer.Randomly;
import sqlancer.Reproducer;
import sqlancer.common.oracle.TestOracle;
import sqlancer.postgres.PostgresGlobalState;
import sqlancer.postgres.PostgresSchema.PostgresColumn;
import sqlancer.postgres.PostgresSchema.PostgresDataType;
import sqlancer.postgres.ast.PostgresColumnValue;
import sqlancer.postgres.ast.PostgresExpression;
import sqlancer.postgres.ast.PostgresPostfixText;

/** Deterministic SQL expressions. One instance belongs to one oracle's generator. */
public final class PostgresArrayPredicates {
    private boolean selected;

    private static final class Stats {
        private static final AtomicLong ELIGIBLE = new AtomicLong();
        private static final AtomicLong GENERATED = new AtomicLong();
        private static final AtomicLong COMPLETED = new AtomicLong();

        static {
            Runtime.getRuntime().addShutdownHook(new Thread(() -> System.out.printf(
                    "ARRAY_STATS eligible=%d generated=%d completed=%d%n", ELIGIBLE.get(), GENERATED.get(),
                    COMPLETED.get())));
        }
    }

    PostgresExpression generate(Randomly random, List<PostgresColumn> ints, int percent) {
        if (ints.isEmpty()) {
            return null;
        }
        Stats.ELIGIBLE.incrementAndGet();
        if (random.getInteger(0, 100) >= percent) {
            return null;
        }
        PostgresColumn column = Randomly.fromList(ints);
        String x = column.getFullQualifiedName() + "::bigint";
        String array = values(random);
        String suffix = Randomly.fromOptions(" = ANY (", " <> ALL (", " < ANY (", " >= ALL (");
        switch (random.getInteger(0, 12)) {
        case 0:
            array = "array_append(" + array + ", " + x + ")";
            break;
        case 1:
            array = "array_prepend(" + x + ", " + array + ")";
            break;
        case 2:
            array = "array_cat(" + array + ", ARRAY[" + x + ",NULL])";
            break;
        case 3:
            array = "array_remove(" + array + ", " + x + ")";
            break;
        case 4:
            array = "array_replace(" + array + ", NULL::bigint, " + x + ")";
            break;
        case 5:
            array = "array_positions(" + array + ", " + x + ")::bigint[]";
            break;
        case 6:
            array = "array_sort(array_append(" + array + ", " + x + "))";
            break;
        case 7:
            array = "array_reverse(array_prepend(" + x + ", " + array + "))";
            break;
        default:
            // A constant array exercises scalar-to-array comparisons without constructors using x.
            break;
        }
        selected = true;
        Stats.GENERATED.incrementAndGet();
        return new PostgresPostfixText(new PostgresColumnValue(column, null),
                "::bigint" + suffix + array + ")", null, PostgresDataType.BOOLEAN);
    }

    private static String values(Randomly random) {
        int length = Randomly.fromOptions(-1, 0, 1, 3, 8, 9, 12, 16);
        if (length < 0) {
            return "NULL::bigint[]";
        }
        StringJoiner literals = new StringJoiner(",", "ARRAY[", "]::bigint[]");
        for (int i = 0; i < length; i++) {
            literals.add(Randomly.fromOptions("NULL", "0", "1", "-1", Integer.toString(random.getInteger(-8, 9))));
        }
        return literals.toString();
    }

    // Count only checks that returned normally. Preserve exceptions and reproduction support.
    public TestOracle<PostgresGlobalState> track(TestOracle<PostgresGlobalState> delegate, int percent) {
        if (percent < 0 || percent > 100) {
            throw new IllegalArgumentException("--array-percent must be between 0 and 100");
        }
        if (percent == 0) {
            return delegate;
        }
        return new TestOracle<PostgresGlobalState>() {
            @Override
            public void check() throws Exception {
                selected = false;
                delegate.check();
                if (selected) {
                    Stats.COMPLETED.incrementAndGet();
                }
            }

            @Override
            public Reproducer<PostgresGlobalState> getLastReproducer() {
                return delegate.getLastReproducer();
            }

            @Override
            public String getLastQueryString() {
                return delegate.getLastQueryString();
            }
        };
    }
}

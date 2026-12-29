import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import sqlancer.Main;

// Use the unmodified SQLancer entry point. The normal CLI rounds counts over 1000.
public final class CourseRunner {
    public static void main(String[] args) throws Exception {
        var options = new ArrayList<String>();
        options.add("--password");
        options.add(Files.readString(Path.of(System.getProperty("user.home"), ".course-pw")).strip());
        options.addAll(Arrays.asList(args));
        int result = Main.executeMain(options.toArray(String[]::new));
        System.out.printf("COURSE_RESULT checks=%d databases=%d actions_ok=%d actions_failed=%d rc=%d%n",
            Main.nrQueries.get(), Main.nrDatabases.get(), Main.nrSuccessfulActions.get(),
            Main.nrUnsuccessfulActions.get(), result);
        System.exit(result);
    }
}

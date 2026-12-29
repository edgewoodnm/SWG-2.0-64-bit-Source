package script;

import java.util.HashMap;
import java.util.Map;

// In-memory identities and object variables for this JVM only.
public final class obj_id {
    public static final obj_id NULL_ID = new obj_id("");
    final String template;
    final Map<String, Number> vars = new HashMap<>();
    obj_id(String template) { this.template = template; }
}

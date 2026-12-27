package script;

import java.util.HashMap;
import java.util.Map;

public final class obj_id {
    private static final Map<Long,obj_id> ids = new HashMap<>();
    public static final obj_id NULL_ID = getObjId(0L);
    private final long value;

    private obj_id(long value) { this.value = value; }
    public static obj_id getObjId(long value) { return ids.computeIfAbsent(value, obj_id::new); }
    public static obj_id getObjId(Long value) { return value == null ? null : getObjId(value.longValue()); }
    public long getValue() { return value; }
    public boolean isAuthoritative() { return World.get(this) != null && World.get(this).authoritative; }
    @Override public String toString() { return Long.toString(value); }
}

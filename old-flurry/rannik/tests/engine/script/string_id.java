package script;

public class string_id {
    public String table, key;
    public string_id() {}
    public string_id(String table,String key) { this.table=table; this.key=key; }
    public string_id(String key) { this(null,key); }
}

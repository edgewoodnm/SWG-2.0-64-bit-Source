package script;

import java.util.HashMap;
import java.util.Map;

public class dictionary extends HashMap<Object,Object> {
    public dictionary() {}
    public dictionary(int size) { super(size); }
    public dictionary(int size,float factor) { super(size,factor); }
    public dictionary(Map<?,?> map) { super(map); }
    public Object put(Object key,int value) { return super.put(key,value); }
    public Object put(Object key,String value) { return super.put(key,value); }
    public Object put(Object key,float value) { return super.put(key,value); }
    public int getInt(Object key) { return ((Number)getOrDefault(key,0)).intValue(); }
    public String getString(Object key) { return (String)get(key); }
    public obj_id getObjId(Object key) { return (obj_id)get(key); }
}

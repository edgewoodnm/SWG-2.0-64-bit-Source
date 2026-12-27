package script;

import java.util.ArrayList;
import java.util.List;

public final class menu_info {
    public final List<menu_info_data> items = new ArrayList<>();
    public int addRootMenu(int type,string_id label) {
        menu_info_data item = new menu_info_data();
        item.id=items.size()+1; item.type=type; item.label=label;
        items.add(item);
        return item.id;
    }
    public menu_info_data getMenuItemById(int id) {
        return items.stream().filter(i -> i.id == id).findFirst().orElse(null);
    }
    public menu_info_data getMenuItemByType(int type) {
        return items.stream().filter(i -> i.type == type).findFirst().orElse(null);
    }
    public menu_info_data addRootMenuOrServerNotify(int type,string_id label) {
        menu_info_data item = getMenuItemByType(type);
        if (item == null) item=getMenuItemById(addRootMenu(type,label));
        item.setServerNotify(true);
        return item;
    }
}

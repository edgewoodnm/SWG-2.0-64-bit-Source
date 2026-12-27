package script.structure;
import script.*;
import script.library.*;
import java.util.Vector;
public class imperial_guild_hall extends script.base_script {
    public int OnAttach(obj_id self) throws InterruptedException { setCapacity(self); messageTo(self,"ensureImperialManagementTerminal",null,20,false); return SCRIPT_CONTINUE; }
    public int OnInitialize(obj_id self) throws InterruptedException { setCapacity(self); messageTo(self,"ensureImperialManagementTerminal",null,20,false); return SCRIPT_CONTINUE; }
    public void setCapacity(obj_id self) throws InterruptedException {
        String template = getTemplateName(self);
        if (template == null || !template.endsWith("player_guildhall_imperial_style_01.iff")) return;
        setObjVar(self, "structure.capacity_override", 3000);
        setObjVar(self, "player_structure.is_guild_hall", 1);
        int base = getPobBaseItemLimit(self);
        int extra = Math.max(0, 3000 - base);
        if (extra > 0) setObjVar(self, "structureChange.storageIncrease", extra);
        else removeObjVar(self, "structureChange.storageIncrease");
    }
    public int ensureImperialManagementTerminal(obj_id self, dictionary params) throws InterruptedException {
        if (!getTemplateName(self).equals("object/building/player/player_guildhall_imperial_style_01.iff")) return SCRIPT_CONTINUE;
        obj_id cell=getCellId(self,"closeta");
        if (!isIdValid(cell)) { LOG("imperialGuildHall","Management terminal repair: closeta unavailable for "+self); return SCRIPT_CONTINUE; }
        String template="object/tangible/terminal/terminal_player_structure.iff";
        obj_id[] baseObjects=getObjIdArrayObjVar(self,player_structure.VAR_BASE_OBJECT);
        if (baseObjects!=null) for (obj_id item:baseObjects) {
            // Never create a duplicate just because an existing base object is unloaded.
            if (isIdValid(item) && !item.isLoaded()) return SCRIPT_CONTINUE;
            if (isIdValid(item) && template.equals(getTemplateName(item))) return SCRIPT_CONTINUE;
        }
        obj_id terminal=null;
        obj_id[] contents=getContents(cell);
        if (contents!=null) for (obj_id item:contents) {
            if (isIdValid(item) && template.equals(getTemplateName(item))) { terminal=item; break; }
        }
        if (!isIdValid(terminal)) {
            location spot=new location(17.88f,2.25f,10.45f,getLocation(self).area,cell);
            terminal=createObjectInCell(template,self,"closeta",spot);
            if (!isIdValid(terminal)) { LOG("imperialGuildHall","Management terminal creation failed: "+self); return SCRIPT_CONTINUE; }
            setYaw(terminal,90);
            if (!persistObject(terminal)) { destroyObject(terminal); LOG("imperialGuildHall","Management terminal persistence failed: "+self); return SCRIPT_CONTINUE; }
        }
        Vector updated=new Vector();
        if (baseObjects!=null) for (obj_id item:baseObjects) updated.add(item);
        updated.add(terminal);
        setObjVar(self,player_structure.VAR_BASE_OBJECT,updated);
        setObjVar(self,"imperialGuildHall.managementTerminal",terminal);
        LOG("imperialGuildHall","Management terminal registered: building="+self+" terminal="+terminal+" cell=closeta");
        return SCRIPT_CONTINUE;
    }
}

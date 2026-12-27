package script.old_flurry;

import script.*;
import script.library.sui;
import script.library.utils;
import java.util.ArrayList;

/** Only Watto's static item uses this chooser. The veteran reward shares its template. */
public class resource_deed_100k extends script.base_script
{
    private static final String ITEM = "item_old_flurry_resource_deed_100k";
    private static final String TEMPLATE = "object/tangible/veteran_reward/resource.iff";
    private static final String OLD_TEMPLATE = "object/tangible/veteran_reward/resource_supply_crate.iff";
    private static final String VETERAN = "systems.veteran_reward.resource";
    private static final String REWARDED = "rewarded"; // Honor redemptions from the previous implementation.
    private static final String DESTROY = "handleWattoVeteranHarvestDestroy";
    private static final int RESOURCE_AMOUNT = 100000;
    private static final int IDLE_SECONDS = 180;
    private static final String ROOT = "resource";
    private static final String TITLE = "100,000-Unit Resource Deed";
    private static final String CLASSES = "handleWattoChooseResourceClass";
    private static final String TYPES = "handleWattoChooseResourceType";
    private static final String STATS = "handleWattoChooseResourceTypeStats";
    private static final String CONFIRM = "handleWattoCreateChosenResourceConfirm";
    private static final String KEY = "old_flurry.watto100k.";
    private static final String[] KEYS = {"owner","page","expires","step","class","classes","types","chosen"};

    private boolean matches(obj_id self) throws InterruptedException {
        if (!ITEM.equals(getStaticItemName(self))) return false;
        String template=getTemplateName(self);
        return TEMPLATE.equals(template) || OLD_TEMPLATE.equals(template);
    }

    private void clear(obj_id self) {
        for (String name : KEYS) self.getScriptVars().remove(KEY + name);
    }

    private void initialize(obj_id self) throws InterruptedException {
        if (!matches(self)) return;
        clear(self);
        // Ordinary crates keep the default 30k chooser. Never run it alongside this chooser.
        if (hasScript(self, VETERAN)) detachScript(self, VETERAN);
        if (hasObjVar(self, REWARDED)) messageTo(self, DESTROY, null, 5, false);
    }

    public int OnAttach(obj_id self) throws InterruptedException {
        initialize(self);
        return SCRIPT_CONTINUE;
    }
    public int OnInitialize(obj_id self) throws InterruptedException {
        initialize(self);
        return SCRIPT_CONTINUE;
    }
    public int handleWattoVeteranHarvestDestroy(obj_id self, dictionary params) throws InterruptedException {
        if (matches(self) && hasObjVar(self, REWARDED)) destroyObject(self);
        return SCRIPT_CONTINUE;
    }

    private boolean ready(obj_id self, obj_id player) throws InterruptedException {
        return matches(self) && !hasScript(self, VETERAN) && !hasObjVar(self, REWARDED)
            && isIdValid(player) && player.equals(utils.getContainingPlayer(self));
    }

    // A missing close callback must never permanently disable the deed.
    private boolean pending(obj_id self, obj_id player) throws InterruptedException {
        deltadictionary state = self.getScriptVars();
        if (!state.hasKey(KEY + "page")) return false;
        if (getGameTime() < state.getInt(KEY + "expires") && player.equals(state.getObjId(KEY + "owner"))) return true;
        clear(self);
        return false;
    }

    public int OnObjectMenuRequest(obj_id self, obj_id player, menu_info menu) throws InterruptedException {
        if (ready(self,player) && !pending(self,player))
            menu.addRootMenu(menu_info_types.ITEM_USE, new string_id("ui_radial", "item_use"));
        return SCRIPT_CONTINUE;
    }

    public int OnObjectMenuSelect(obj_id self, obj_id player, int item) throws InterruptedException {
        if (item == menu_info_types.ITEM_USE && ready(self,player)) {
            if (pending(self,player))
                sendSystemMessageTestingOnly(player, "Your resource chooser is open. If it disappeared, try again after three minutes.");
            else
                chooseClass(self,player,ROOT);
        }
        return SCRIPT_CONTINUE;
    }

    private void fail(obj_id self, obj_id player) throws InterruptedException {
        clear(self);
        sendSystemMessageTestingOnly(player, "Unable to open the resource chooser. Your deed is still available. Please try again.");
    }

    private void show(obj_id self, obj_id player, int pid, String step) throws InterruptedException {
        if (pid < 0 || !sui.showSUIPage(pid)) {
            fail(self,player);
            return;
        }
        deltadictionary state=self.getScriptVars();
        state.put(KEY + "owner",player);
        state.put(KEY + "page",pid);
        state.put(KEY + "step",step);
        state.put(KEY + "expires",getGameTime()+IDLE_SECONDS);
    }

    private obj_id reply(obj_id self, dictionary params, String step) throws InterruptedException {
        deltadictionary state=self.getScriptVars();
        if (!state.hasKey(KEY + "page") || !step.equals(state.getString(KEY + "step"))) return null;
        if (params==null || params.isEmpty()) {
            clear(self);
            return null;
        }
        if (!params.containsKey("pageId") || params.getInt("pageId") != state.getInt(KEY + "page")) return null;
        obj_id player=sui.getPlayerId(params);
        if (!isIdValid(player) || !player.equals(state.getObjId(KEY + "owner"))) return null;
        if (!ready(self,player)) {
            clear(self);
            return null;
        }
        if (!pending(self,player)) {
            sendSystemMessageTestingOnly(player,"This resource selection expired. Use your deed again to choose a resource.");
            return null;
        }
        // Consume one reply. The next page receives a fresh ID even for repeated class navigation.
        state.remove(KEY + "page");
        return player;
    }

    private void list(obj_id self, obj_id player, String prompt, String[] labels, String step, boolean back) throws InterruptedException {
        if (labels==null || labels.length==0) {
            fail(self,player);
            return;
        }
        int pid=sui.listbox(self,player,prompt,sui.OK_CANCEL,TITLE,labels,step,false,false);
        if (pid>=0 && back) sui.setSUIProperty(pid,sui.LISTBOX_BTN_CANCEL,sui.PROP_TEXT,"@back");
        show(self,player,pid,step);
    }

    private void chooseClass(obj_id self, obj_id player, String parent) throws InterruptedException {
        if (parent==null || parent.isEmpty()) {
            clear(self);
            return;
        }
        boolean top=ROOT.equals(parent);
        String[] children=getImmediateResourceChildClasses(parent);
        if (children==null) {
            fail(self,player);
            return;
        }
        deltadictionary state=self.getScriptVars();
        state.put(KEY + "class",parent);
        if (!top && children.length==0) {
            obj_id[] types=getResourceTypes(parent);
            if (types==null || types.length==0) {
                fail(self,player);
                return;
            }
            state.put(KEY + "types",types);
            list(self,player,"Select a resource from " + getResourceClassName(parent),getResourceNames(types),TYPES,true);
            return;
        }
        ArrayList<String> visible=new ArrayList<>();
        for (String child : children) {
            if (child==null || (top && ("energy".equals(child) || "space_resource".equals(child)))) continue;
            if (hasResourceType(child)) visible.add(child);
        }
        if (visible.isEmpty()) {
            fail(self,player);
            return;
        }
        String[] classes=visible.toArray(new String[0]);
        state.put(KEY + "classes",classes);
        list(self,player,top ? "Choose a resource category for 100,000 units." : "Choose a category under " + getResourceClassName(parent),
            getResourceClassNames(classes),CLASSES,!top);
    }

    private void back(obj_id self, obj_id player, String parent) throws InterruptedException {
        if (parent==null || ROOT.equals(parent)) clear(self);
        else chooseClass(self,player,getResourceParentClass(parent));
    }

    public int handleWattoChooseResourceClass(obj_id self, dictionary params) throws InterruptedException {
        obj_id player=reply(self,params,CLASSES);
        if (player==null) return SCRIPT_CONTINUE;
        deltadictionary state=self.getScriptVars();
        String parent=state.getString(KEY + "class");
        if (sui.getIntButtonPressed(params)==sui.BP_OK) {
            String[] classes=state.getStringArray(KEY + "classes");
            int row=sui.getListboxSelectedRow(params);
            chooseClass(self,player,row>=0 && row<classes.length ? classes[row] : parent);
        } else back(self,player,parent);
        return SCRIPT_CONTINUE;
    }

    private String[] details(obj_id resource) throws InterruptedException {
        resource_attribute[] attributes=getResourceAttributes(resource);
        if (attributes==null) return null;
        String[] lines=new String[attributes.length+1];
        lines[0]="Resource name = " + getResourceName(resource);
        for (int i=0;i<attributes.length;i++)
            lines[i+1]="@" + new string_id("obj_attr_n",attributes[i].getName()) + " = " + attributes[i].getValue();
        return lines;
    }

    public int handleWattoChooseResourceType(obj_id self, dictionary params) throws InterruptedException {
        obj_id player=reply(self,params,TYPES);
        if (player==null) return SCRIPT_CONTINUE;
        deltadictionary state=self.getScriptVars();
        String parent=state.getString(KEY + "class");
        if (sui.getIntButtonPressed(params)!=sui.BP_OK) {
            back(self,player,parent);
        } else {
            obj_id[] types=state.getObjIdArray(KEY + "types");
            int row=sui.getListboxSelectedRow(params);
            if (row<0 || row>=types.length || !isIdValid(types[row])) chooseClass(self,player,parent);
            else {
                state.put(KEY + "chosen",types[row]);
                list(self,player,"Review the resource before redeeming your deed.",details(types[row]),STATS,true);
            }
        }
        return SCRIPT_CONTINUE;
    }

    public int handleWattoChooseResourceTypeStats(obj_id self, dictionary params) throws InterruptedException {
        obj_id player=reply(self,params,STATS);
        if (player==null) return SCRIPT_CONTINUE;
        deltadictionary state=self.getScriptVars();
        obj_id chosen=state.getObjId(KEY + "chosen");
        if (sui.getIntButtonPressed(params)!=sui.BP_OK || !isIdValid(chosen)) {
            chooseClass(self,player,state.getString(KEY + "class"));
            return SCRIPT_CONTINUE;
        }
        String[] lines=details(chosen);
        if (lines==null) {
            fail(self,player);
            return SCRIPT_CONTINUE;
        }
        int pid=sui.createSUIPage(sui.SUI_MSGBOX,self,player,CONFIRM);
        if (pid>=0) {
            setSUIProperty(pid,sui.MSGBOX_TITLE,sui.PROP_TEXT,TITLE);
            setSUIProperty(pid,sui.MSGBOX_PROMPT,sui.PROP_TEXT,
                "Use this deed for 100,000 units of the selected resource?\n\n" + String.join("\n",lines));
            sui.msgboxButtonSetup(pid,sui.OK_CANCEL);
            setSUIProperty(pid,sui.MSGBOX_BTN_OK,sui.PROP_TEXT,"Confirm");
            setSUIProperty(pid,sui.MSGBOX_BTN_CANCEL,sui.PROP_TEXT,"@back");
        }
        show(self,player,pid,CONFIRM);
        return SCRIPT_CONTINUE;
    }

    public int handleWattoCreateChosenResourceConfirm(obj_id self, dictionary params) throws InterruptedException {
        obj_id player=reply(self,params,CONFIRM);
        if (player==null) return SCRIPT_CONTINUE;
        deltadictionary state=self.getScriptVars();
        if (sui.getIntButtonPressed(params)!=sui.BP_OK) {
            chooseClass(self,player,state.getString(KEY + "class"));
            return SCRIPT_CONTINUE;
        }
        obj_id chosen=state.getObjId(KEY + "chosen");
        clear(self);
        obj_id inventory=utils.getInventoryContainer(player);
        if (!isIdValid(chosen) || !isIdValid(inventory)
            || !isIdValid(createResourceCrate(chosen,RESOURCE_AMOUNT,inventory))) {
            sendSystemMessageTestingOnly(player,"The resource crate could not be delivered. Check your inventory space and use the deed again.");
            return SCRIPT_CONTINUE;
        }
        // If persistence fails after delivery, consume the deed immediately to prevent repeat payment.
        if (!setObjVar(self,REWARDED,true) || !messageTo(self,DESTROY,null,1,false)) destroyObject(self);
        CustomerServiceLog("veteran","Watto deed granted %TU 100000 units of " + chosen,player);
        sendSystemMessageTestingOnly(player,"Your deed delivered 100,000 units of " + getResourceName(chosen) + " to your inventory.");
        return SCRIPT_CONTINUE;
    }
}

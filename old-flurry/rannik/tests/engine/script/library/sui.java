package script.library;

import script.*;

public class sui extends base_script {
    public static final int OK_CANCEL=1, BP_OK=0, BP_CANCEL=1;
    public static int listbox(obj_id owner,obj_id player,String prompt,int buttons,String title,String[] options,
                              String callback,boolean single,boolean modal) {
        return World.open(owner,player,prompt,title,options,callback);
    }
    public static void setPid(obj_id id,int pid,String key) { if (pid!=0) utils.setScriptVar(id,"pid."+key,pid); }
    public static int getPid(obj_id id,String key) { return utils.getIntScriptVar(id,"pid."+key); }
    public static boolean hasPid(obj_id id,String key) { return utils.hasScriptVar(id,"pid."+key); }
    public static void removePid(obj_id id,String key) { utils.removeScriptVar(id,"pid."+key); }
    public static obj_id getPlayerId(dictionary params) { return params.getObjId("player"); }
    public static int getIntButtonPressed(dictionary params) {
        String button=params.getString("buttonPressed");
        if ("Ok".equals(button)) return "true".equals(params.getString("this.otherPressed")) ? 2 : BP_OK;
        return "Revert".equals(button) ? 2 : BP_CANCEL;
    }
    public static int getListboxSelectedRow(dictionary params) {
        String row=params.getString("List.lstList.SelectedRow");
        return row==null ? -1 : Integer.parseInt(row);
    }
}

package script.hoth;
import script.*;
import script.library.*;
public class ice_crystal extends script.base_script {
 public int OnAttach(obj_id self)throws InterruptedException{return queue(self);}
 public int OnInitialize(obj_id self)throws InterruptedException{return queue(self);}
 private int queue(obj_id self)throws InterruptedException{hoth_crystal.repair(self);messageTo(self,"repairHothCrystal",null,1,false);return SCRIPT_CONTINUE;}
 public int OnTransferred(obj_id self,obj_id source,obj_id dest,obj_id who)throws InterruptedException{messageTo(self,"repairHothCrystal",null,1,false);return SCRIPT_CONTINUE;}
 public int repairHothCrystal(obj_id self,dictionary d)throws InterruptedException{hoth_crystal.repair(self);return SCRIPT_CONTINUE;}
}

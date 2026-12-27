package script.library;
import script.*;
/** Scoped correction: retain the original color-12 damage profile; use native frozen blade shader 2. */
public class hoth_crystal extends script.base_script {
 public static boolean repair(obj_id item)throws InterruptedException{
  if(!isIdValid(item)||!exists(item)||!"item_hoth_ice_crystal_06_01".equals(static_item.getStaticItemName(item)))return false;
  setObjVar(item,jedi.VAR_CRYSTAL_STATS+"."+jedi.VAR_COLOR,12);setObjVar(item,jedi.VAR_CRYSTAL_STATS+"."+jedi.VAR_SHADER,2);
  if(jedi.isCrystalTuned(item))setName(item,"Hoth Crystal (tuned)");else setName(item,new string_id("static_item_n","item_hoth_ice_crystal_06_01"));
  setDescriptionStringId(item,new string_id("static_item_d","item_hoth_ice_crystal_06_01"));
  obj_id parent=getContainedBy(item);if(isIdValid(parent)&&!jedi.isLightsaber(parent))parent=getContainedBy(parent);
  if(isIdValid(parent)&&exists(parent)&&jedi.isLightsaber(parent))jedi.setSaberColor(parent,12,2);
  return true;
 }
}

package script;

public final class location {
    public float x, y, z;
    public String area;
    public obj_id cell;

    public location() { this(0,0,0); }
    public location(float x,float y,float z) { this(x,y,z,World.scene); }
    public location(float x,float y,float z,String area) { this(x,y,z,area,null); }
    public location(float x,float y,float z,String area,obj_id cell) {
        this.x=x; this.y=y; this.z=z; this.area=area; this.cell=cell;
    }
    public location(location other) { this(other.x,other.y,other.z,other.area,other.cell); }
}

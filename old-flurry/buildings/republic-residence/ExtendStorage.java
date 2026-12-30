import java.util.*;
import jdk.internal.org.objectweb.asm.*;
import jdk.internal.org.objectweb.asm.tree.*;

/** Extend the five existing warehouse storage checks to this single additional house. */
public final class ExtendStorage implements Opcodes {
    static final String HOUSE = "object/building/player/player_house_of_warehouse.iff";
    static final String KEY = "structureChange.storageIncrease";
    static final String LIBRARY = "script/library/player_structure";
    static final String TERMINAL = "script/terminal/terminal_structure";
    static final String ID = "Lscript/obj_id;";
    static final String MUTATE = "(" + ID + ID + ID + "I)Z";
    static final Map<String,String> LIB = Map.of("incrementStorageAmount", MUTATE,
                                                "decrementStorageAmount", MUTATE);
    static final Map<String,String> UI = Map.of(
        "OnObjectMenuRequest", "(" + ID + ID + "Lscript/menu_info;)I",
        "OnObjectMenuSelect", "(" + ID + ID + "I)I",
        "handleStorageRedeedChoice", "(" + ID + "Lscript/dictionary;)I");

    static void require(boolean cond, String why) {
        if (!cond) throw new IllegalArgumentException(why);
    }
    static boolean call(AbstractInsnNode n, String owner, String method, String desc) {
        if (!(n instanceof MethodInsnNode) || n.getOpcode() != INVOKESTATIC) return false;
        MethodInsnNode m = (MethodInsnNode)n;
        return owner.equals(m.owner) && method.equals(m.name) && desc.equals(m.desc);
    }
    static void extend(String owner, MethodNode m) {
        int count = 0;
        for (AbstractInsnNode n : m.instructions.toArray()) {
            if (!(n instanceof LdcInsnNode) || !HOUSE.equals(((LdcInsnNode)n).cst)) continue;
            AbstractInsnNode arg=n.getNext(), get=arg.getNext(), eq=get.getNext();
            require(arg instanceof VarInsnNode && arg.getOpcode()==ALOAD
                    && call(get, owner, "getTemplateName", "(" + ID + ")Ljava/lang/String;")
                    && eq.getOpcode()==INVOKEVIRTUAL && ((MethodInsnNode)eq).owner.equals("java/lang/String")
                    && ((MethodInsnNode)eq).name.equals("equals") && ((MethodInsnNode)eq).desc.equals("(Ljava/lang/Object;)Z"),
                    m.name+" invalid warehouse check");
            // Keep the template name on the stack for the second comparison.
            // Input [warehouse, template] -> [template, warehouse, template].
            m.instructions.insert(get, new InsnNode(DUP_X1));
            InsnList code=new InsnList();
            code.add(new InsnNode(SWAP));
            code.add(new LdcInsnNode("object/building/player/player_house_of_republic_residence.iff"));
            code.add(new InsnNode(SWAP));
            code.add(eq.clone(null));
            code.add(new InsnNode(IOR));
            m.instructions.insert(eq, code);
            ++count;
        }
        require(count==1, "expected one matching guard "+m.name);
        m.maxStack++;
    }

    public static void main(String[] args) throws Exception {
        String owner = args[0];
        ClassReader reader = new ClassReader(System.in.readAllBytes());
        require((owner.equals(LIBRARY) || owner.equals(TERMINAL)) && owner.equals(reader.getClassName()),
                "class name mismatch");
        Map<String,String> pending = new HashMap<>(owner.equals(LIBRARY) ? LIB : UI);
        // Original constant pool, fields and unmodified methods are copied directly.
        ClassWriter out = new ClassWriter(reader, 0);
        reader.accept(new ClassVisitor(ASM6, out) {
            @Override public MethodVisitor visitMethod(int access, String name, String desc,
                                                       String signature, String[] exceptions) {
                MethodVisitor target = super.visitMethod(access, name, desc, signature, exceptions);
                if (!pending.containsKey(name)) return target;
                require(desc.equals(pending.remove(name)) && ((access & ACC_STATIC) != 0) == owner.equals(LIBRARY),
                        name + " descriptor mismatch");
                return new MethodNode(ASM6, access, name, desc, signature, exceptions) {
                    @Override public void visitEnd() {
                        extend(owner, this);
                        accept(target);
                    }
                };
            }
        }, 0);
        require(pending.isEmpty(), "missing methods " + pending);
        System.out.write(out.toByteArray());
        System.out.flush();
    }
}

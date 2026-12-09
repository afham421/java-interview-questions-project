package JavaQuestions;

import java.util.ArrayList;
import java.util.List;

/**
 * Autoboxing  = primitive → wrapper  (int → Integer)
 * Unboxing    = wrapper → primitive  (Integer → int)
 *
 * Primitive ↔ Wrapper:
 * int→Integer, char→Character, double→Double, boolean→Boolean,
 * byte→Byte, short→Short, long→Long, float→Float
 *
 * Useful with collections/generics (they need objects, not primitives).
 */
public class Auto_Boxing {

    public static void main(String[] args) {
        List<Integer> numbers = new ArrayList<>();

        int num = 5;
        numbers.add(num);  // Autoboxing: int → Integer
        numbers.add(10);   // Autoboxing: 10 → Integer.valueOf(10)

        int num1 = numbers.get(1); // Unboxing: Integer → int
        System.out.println(num1);  // 10

        // Unboxing null → NullPointerException
        Integer obj = null;
        try {
            int num2 = obj; // NPE
            System.out.println(num2);
        } catch (NullPointerException e) {
            System.out.println("Caught NullPointerException on null unboxing");
        }

        // Interview gotcha: Integer cache (-128 to 127)
        Integer a = 100;
        Integer b = 100;
        Integer c = 200;
        Integer d = 200;
        System.out.println(a == b); // true  (same cached object)
        System.out.println(c == d); // false (outside cache → different objects)
        System.out.println(c.equals(d)); // true (value compare)
    }
}

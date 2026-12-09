package JavaQuestions;

import java.util.function.Function;

public class HigherOrderFunctions {

//    🔁 What is a Higher-Order Function in Java?
//    A higher-order function is a function that:
//
//    Takes another function as an argument, or
//
//    Returns a function as a result.
//
//    This is common in functional programming, and Java supports it starting from Java 8,
//    using lambda expressions and the java.util.function package (Function, Predicate, Consumer, Supplier...).
//    Everyday examples: Stream map(), filter(), forEach().


    // HOF that RETURNS a function
    public static Function<Integer, Integer> multiplier(int factor) {
        return n -> n * factor;
    }


    // HOF that TAKES a function as an argument
    public static void applyFunction(int x, Function<Integer, Integer> func) {
        System.out.println(func.apply(x));
    }


    public static void main(String[] args) {

        // Usage
        applyFunction(5, n -> n * n);  // Output: 25


        Function<Integer, Integer> times3 = multiplier(3);
        System.out.println(times3.apply(5));  // Output: 15


        System.out.println(">>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>>");
        // Define two operations using lambda expressions
        Function<Integer, Integer> addTen = x -> x + 10;
        Function<Integer, Integer> multiplyByTwo = x -> x * 2;

        // Use the higher-order function to apply these operations
        int result1 = applyOperation(5, addTen); // Adds 10 to 5
        int result2 = applyOperation(5, multiplyByTwo); // Multiplies 5 by 2

        System.out.println("Result of adding 10: " + result1); // Outputs: 15
        System.out.println("Result of multiplying by 2: " + result2); // Outputs: 10

        Danceable d = () -> {
            System.out.println("implementation by lambda expression");
        };
        // both implementations are same
        Danceable d2 = new Danceable() { // anonymous class have no name here we just store this implementation into d2
            @Override
            public void dance() {
                System.out.println("implementation by anonymous class expression");
            }
        };

        Sarkar sarkar = new Sarkar();
        sarkar.testing(d);  // pass behavior (function) as an argument
        sarkar.testing(d2); // pass behavior (function) as an argument


    }


    // Higher-order function that takes a Function as an argument
    public static int applyOperation(int number, Function<Integer, Integer> operation) {
        return operation.apply(number);
    }





}

class Sarkar{
//    Java, especially starting with Java 8, introduced functional programming features such as lambda expressions, method references, and functional interfaces
//    that make it possible to write higher-order functions.
    // HOF: takes a function/behavior as an argument (does NOT return a function — returns void)
    public void testing(Danceable danceable) {
        danceable.dance();
    }

}
// Functional interface = exactly one abstract method (default/static methods allowed). Enables lambdas.
@FunctionalInterface
interface Danceable{
     void dance();// Single abstract method
}

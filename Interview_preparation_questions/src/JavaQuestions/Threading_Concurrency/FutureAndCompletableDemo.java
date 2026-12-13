package JavaQuestions.Threading_Concurrency;

import java.util.concurrent.*;

/**
 * Demo: Future vs CompletableFuture + thenApply vs thenCompose
 *
 * Related notes: `Future And Completable Future`, `callable vs future`, `ExecutorService`
 *
 * Interview points shown here:
 * 1) Future = result handle from ExecutorService.submit (mostly get/isDone/cancel)
 * 2) CompletableFuture can be completed manually with complete(value)
 * 3) thenApply maps value -> value (can nest CF if misused)
 * 4) thenCompose flatMaps value -> CompletableFuture (preferred for async chain)
 * 5) Always shut down executors you create
 */
public class FutureAndCompletableDemo {

    public static void main(String[] args) throws Exception {
        demoClassicFuture();
        demoManualCompletableFuture();
        demoThenApplyVsThenCompose();
    }

    /** 1) Classic Future from ExecutorService */
    private static void demoClassicFuture() throws Exception {
        System.out.println("\n=== 1) Future ===");
        ExecutorService executor = Executors.newSingleThreadExecutor();
        try {
            Future<String> future = executor.submit(() -> {
                TimeUnit.SECONDS.sleep(1);
                return "Future Result";
            });

            // Prefer isDone checks sparingly; get(timeout) is clearer than busy-wait
            String result = future.get(3, TimeUnit.SECONDS);
            System.out.println("result = " + result);

            // LIMIT: hard to chain/combine dependent async steps cleanly with Future alone
        } finally {
            executor.shutdown();
            executor.awaitTermination(2, TimeUnit.SECONDS);
        }
    }

    /** 2) CompletableFuture completed manually from another task */
    private static void demoManualCompletableFuture() throws Exception {
        System.out.println("\n=== 2) CompletableFuture.complete() ===");
        ExecutorService executor = Executors.newSingleThreadExecutor();
        try {
            CompletableFuture<String> cf = new CompletableFuture<>();

            executor.submit(() -> {
                try {
                    TimeUnit.SECONDS.sleep(1);
                    cf.complete("CompletableFuture Result"); // complete without return from Callable
                } catch (InterruptedException e) {
                    Thread.currentThread().interrupt();
                    cf.completeExceptionally(e);
                }
            });

            // Non-blocking registration (runs when complete):
            cf.thenAccept(result -> System.out.println("callback got: " + result));

            // Blocking wait at the boundary if needed:
            System.out.println("get() = " + cf.get(3, TimeUnit.SECONDS));
        } finally {
            executor.shutdown();
            executor.awaitTermination(2, TimeUnit.SECONDS);
        }
    }

    /** 3) thenApply vs thenCompose */
    private static void demoThenApplyVsThenCompose() throws Exception {
        System.out.println("\n=== 3) thenApply vs thenCompose ===");

        // thenApply: T -> U  (sync mapping)
        CompletableFuture<String> mapped =
                CompletableFuture.supplyAsync(() -> "hello")
                        .thenApply(hello -> hello + " world");
        System.out.println("thenApply map = " + mapped.get());

        // WRONG tool for async next stage: thenApply returns nested CF
        CompletableFuture<CompletableFuture<String>> nested =
                getHello().thenApply(FutureAndCompletableDemo::getWorld);
        System.out.println("nested get().get() = " + nested.get().get());

        // RIGHT tool: thenCompose flattens  T -> CompletableFuture<U>
        CompletableFuture<String> flat =
                getHello().thenCompose(FutureAndCompletableDemo::getWorld);
        System.out.println("thenCompose = " + flat.get());

        // Exception style (bonus)
        CompletableFuture.supplyAsync(() -> {
                    if (true) throw new RuntimeException("boom");
                    return "ok";
                })
                .exceptionally(ex -> "recovered: " + ex.getCause().getMessage())
                .thenAccept(v -> System.out.println("exceptionally = " + v))
                .join();
    }

    private static CompletableFuture<String> getHello() {
        return CompletableFuture.supplyAsync(() -> "Hello");
    }

    private static CompletableFuture<String> getWorld(String hello) {
        return CompletableFuture.supplyAsync(() -> hello + "World");
    }
}

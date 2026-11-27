let primes_limit = 8_000_000
let fibonacci_n = 43
let mandel_size = 2048
let mandel_max_iter = 256
let tree_min_depth = 4
let tree_long_depth = 20
let tree_short_max = 16
let knuc_length = 3_000_000
let knuc_seed = 123_456_789
let knuc_probes = 1024
let knuc_ks = [1; 2; 3; 4; 6; 12; 18]
let knuc_query = "GGTATTTTAATTTATAGT"
let text_rounds = 2000
let text_tokens = 4096
let text_seed = 521_288_629
let dispatch_calls = 64_000_000
let dispatch_seed = 88_675_123
let dispatch_objects = 64
let mask32 = 0xFFFFFFFF

external now : unit -> float = "bench_now"
let report name checksum secs = Printf.printf "%s %d %.3f\n" name checksum secs

let xorshift x =
  let x = x lxor ((x lsl 13) land mask32) in
  let x = x lxor (x lsr 17) in
  x lxor ((x lsl 5) land mask32)

let is_prime n =
  if n < 2 then false
  else if n < 4 then true
  else if n mod 2 = 0 || n mod 3 = 0 then false
  else begin
    let i = ref 5 and p = ref true in
    while !p && !i * !i <= n do
      if n mod !i = 0 || n mod (!i + 2) = 0 then p := false else i := !i + 6
    done;
    !p
  end

let bench_primes limit =
  let count = ref 0 in
  for i = 2 to limit - 1 do if is_prime i then incr count done;
  !count

let rec fib n = if n < 2 then n else fib (n - 1) + fib (n - 2)

let bench_mandelbrot size =
  let checksum = ref 0 in
  for py = 0 to size - 1 do
    let cy = float_of_int py /. float_of_int size *. 3.0 -. 1.5 in
    for px = 0 to size - 1 do
      let cx = float_of_int px /. float_of_int size *. 3.0 -. 2.0 in
      let zx = ref 0.0 and zy = ref 0.0 and iter = ref 0 in
      while !iter < mandel_max_iter && !zx *. !zx +. !zy *. !zy <= 4.0 do
        let nx = !zx *. !zx -. !zy *. !zy +. cx in
        zy := 2.0 *. !zx *. !zy +. cy;
        zx := nx;
        incr iter
      done;
      checksum := !checksum + !iter
    done
  done;
  !checksum

type tree = Empty | Node of tree * tree * int

let rec make_tree item depth =
  if depth = 0 then Node (Empty, Empty, item)
  else
    let left = make_tree (2 * item + 1) (depth - 1) in
    let right = make_tree (2 * item + 2) (depth - 1) in
    Node (left, right, item)

let rec check_tree = function
  | Node (Empty, _, item) -> item
  | Node (l, r, item) -> item + check_tree l + check_tree r
  | Empty -> 0

let bench_binary_trees long_depth short_max =
  let checksum = ref 0 in
  let long_lived = make_tree 0 long_depth in
  let d = ref tree_min_depth in
  while !d <= short_max do
    let iters = 1 lsl (short_max - !d + tree_min_depth) in
    for i = 0 to iters - 1 do
      checksum := !checksum + check_tree (make_tree (i + 1) !d)
    done;
    checksum := !checksum + check_tree long_lived;
    d := !d + 2
  done;
  !checksum

let bench_knucleotide length =
  let buf = Bytes.create length in
  let x = ref knuc_seed in
  for i = 0 to length - 1 do
    x := xorshift !x;
    let r = !x lsr 24 in
    Bytes.set buf i (if r < 77 then 'A' else if r < 128 then 'C' else if r < 179 then 'G' else 'T')
  done;
  let seq = Bytes.to_string buf in
  let step = (length - 18) / (knuc_probes - 1) in
  let checksum = ref 0 in
  List.iter (fun k ->
    let counts = Hashtbl.create 16 in
    let count key = match Hashtbl.find_opt counts key with Some c -> !c | None -> 0 in
    for i = 0 to length - k do
      let key = String.sub seq i k in
      match Hashtbl.find_opt counts key with Some c -> incr c | None -> Hashtbl.add counts key (ref 1)
    done;
    checksum := !checksum + Hashtbl.length counts;
    Hashtbl.iter (fun _ c -> checksum := !checksum + !c * !c) counts;
    for j = 0 to knuc_probes - 1 do
      checksum := !checksum + (j + 1) * count (String.sub seq (j * step) k)
    done;
    checksum := !checksum + count (String.sub knuc_query 0 k)
  ) knuc_ks;
  !checksum

let bench_text rounds tokens =
  let buf = Buffer.create 16 in
  let x = ref text_seed in
  let total = ref 0 and sum = ref 0 in
  for _ = 1 to rounds do
    Buffer.clear buf;
    for i = 0 to tokens - 1 do
      x := xorshift !x;
      let v = (!x lsr 4) lsr ((!x land 7) * 4) in
      let v = if !x land 8 <> 0 then -v else v in
      if i > 0 then Buffer.add_char buf ' ';
      Buffer.add_string buf (string_of_int v)
    done;
    total := !total + Buffer.length buf;
    List.iter (fun token -> sum := !sum + int_of_string token)
      (String.split_on_char ' ' (Buffer.contents buf))
  done;
  !total + abs !sum

let op_add p = let apply a = (a + p) land mask32 in apply
let op_xor p = let apply a = a lxor p in apply
let op_mul p = let apply a = (a * p) land mask32 in apply
let op_shift p = let apply a = ((a lxor (a lsr 5)) + p) land mask32 in apply
let op_rotate p = let apply a = (((a lsl 3) land mask32) lor (a lsr 29)) lxor p in apply
let op_not p = let apply a = ((a lxor mask32) + p) land mask32 in apply

let bench_dispatch calls =
  let kinds = [| op_add; op_xor; op_mul; op_shift; op_rotate; op_not |] in
  let x = ref dispatch_seed in
  let ops = Array.make dispatch_objects (op_add 0) in
  for i = 0 to dispatch_objects - 1 do
    x := xorshift !x;
    ops.(i) <- kinds.(i mod Array.length kinds) ((!x lsr 16) lor 1)
  done;
  let acc = ref !x and total = ref 0 in
  for i = 0 to calls - 1 do
    acc := ops.(((!acc lsr 16) lxor !acc lxor i) land (dispatch_objects - 1)) !acc;
    total := !total + (!acc land 255)
  done;
  !total + !acc

let () =
  let timed name f =
    let t = now () in
    let r = f () in
    report name r (now () -. t)
  in
  timed "primes" (fun () -> bench_primes primes_limit);
  timed "fib" (fun () -> fib fibonacci_n);
  timed "mandelbrot" (fun () -> bench_mandelbrot mandel_size);
  timed "binarytrees" (fun () -> bench_binary_trees tree_long_depth tree_short_max);
  timed "knucleotide" (fun () -> bench_knucleotide knuc_length);
  timed "text" (fun () -> bench_text text_rounds text_tokens);
  timed "dispatch" (fun () -> bench_dispatch dispatch_calls)

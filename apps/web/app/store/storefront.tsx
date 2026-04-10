"use client";

import { useEffect, useMemo, useState } from "react";

import { SupportAssistant } from "../../components/support-assistant";
import { categories, products, type StoreProduct } from "./mock-data";

type CartLine = {
  sku: string;
  quantity: number;
  finish: string;
};

function formatCurrency(value: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0
  }).format(value);
}

type CommerceExperienceProps = {
  initialSupportOpen?: boolean;
  initialMessage?: string;
};

export function CommerceExperience({ initialSupportOpen = false, initialMessage }: CommerceExperienceProps) {
  const [selectedCategory, setSelectedCategory] = useState<(typeof categories)[number]["name"] | "All">("All");
  const [supportOpen, setSupportOpen] = useState(false);
  const [checkoutOpen, setCheckoutOpen] = useState(false);
  const [paymentFailed, setPaymentFailed] = useState(false);
  const [checkoutStage, setCheckoutStage] = useState<"details" | "processing" | "gateway" | "failed">("details");
  const [cart, setCart] = useState<CartLine[]>([
    { sku: "LUMA-LAMP-LINE", quantity: 1, finish: "Sand" },
    { sku: "LUMA-BOWL-STONE", quantity: 1, finish: "Stone" }
  ]);

  const visibleProducts =
    selectedCategory === "All" ? products : products.filter((product) => product.category === selectedCategory);

  const cartItems = cart.map((line) => ({
    ...line,
    product: products.find((product) => product.sku === line.sku) ?? products[0]
  }));

  const cartCount = cartItems.reduce((sum, line) => sum + line.quantity, 0);
  const subtotal = cartItems.reduce((sum, line) => sum + line.product.price * line.quantity, 0);
  const shipping = subtotal >= 250 ? 0 : 16;
  const tax = Math.round(subtotal * 0.09);
  const total = subtotal + shipping + tax;

  const categoryDescription = useMemo(() => {
    if (selectedCategory === "All") {
      return "Collected home essentials with calm materials, warm finishes, and quick delivery.";
    }

    return categories.find((category) => category.name === selectedCategory)?.description ?? "";
  }, [selectedCategory]);

  useEffect(() => {
    if (initialSupportOpen) {
      setSupportOpen(true);
    }
  }, [initialSupportOpen]);

  function addToCart(product: StoreProduct) {
    const finish = product.finishes[0];

    setCart((current) => {
      const existing = current.find((line) => line.sku === product.sku && line.finish === finish);
      if (existing) {
        return current.map((line) =>
          line.sku === product.sku && line.finish === finish
            ? { ...line, quantity: line.quantity + 1 }
            : line
        );
      }

      return [...current, { sku: product.sku, quantity: 1, finish }];
    });
  }

  function updateQuantity(sku: string, finish: string, delta: number) {
    setCart((current) =>
      current
        .map((line) =>
          line.sku === sku && line.finish === finish
            ? { ...line, quantity: Math.max(0, line.quantity + delta) }
            : line
        )
        .filter((line) => line.quantity > 0)
    );
  }

  function openCheckout() {
    setPaymentFailed(false);
    setCheckoutStage("details");
    setCheckoutOpen(true);
  }

  useEffect(() => {
    if (!checkoutOpen || checkoutStage !== "processing") {
      return;
    }

    const timer = window.setTimeout(() => {
      setCheckoutStage("gateway");
    }, 1200);

    return () => {
      window.clearTimeout(timer);
    };
  }, [checkoutOpen, checkoutStage]);

  useEffect(() => {
    if (!checkoutOpen || checkoutStage !== "gateway") {
      return;
    }

    const timer = window.setTimeout(() => {
      setCheckoutStage("failed");
      setPaymentFailed(true);
    }, 1500);

    return () => {
      window.clearTimeout(timer);
    };
  }, [checkoutOpen, checkoutStage]);

  function badgeClassName(badge: string) {
    if (badge === "Best seller") {
      return "bg-orange-500/92 text-white shadow-[0_10px_24px_rgba(249,115,22,0.28)]";
    }
    if (badge === "New") {
      return "bg-sky-500/90 text-white shadow-[0_10px_24px_rgba(14,165,233,0.24)]";
    }
    if (badge === "Limited run") {
      return "bg-slate-900/88 text-white shadow-[0_10px_24px_rgba(15,23,42,0.2)]";
    }
    return "bg-white/92 text-slate-700 shadow-sm";
  }

  return (
    <div className="grid gap-6">
      <section className="fade-up rounded-[2rem] border border-line bg-white p-7 shadow-[0_24px_80px_rgba(15,23,42,0.05)]">
        <div className="flex flex-col gap-5 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl">
            <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Luma Home</div>
            <h1 className="mt-3 text-4xl font-semibold tracking-tight text-slate-950">
              Everyday pieces for calm, well-kept spaces.
            </h1>
            <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-600">
              Shop warm lighting, kitchen staples, soft textiles, and quiet decor designed to live well together.
            </p>
          </div>

          <div className="flex flex-wrap gap-3">
            <button
              className="soft-press min-h-11 min-w-[176px] rounded-full bg-ink px-5 py-3 text-sm font-medium text-white"
              onClick={() => {
                const catalog = document.getElementById("catalog");
                catalog?.scrollIntoView({ behavior: "smooth", block: "start" });
              }}
              type="button"
            >
              Browse collection
            </button>
          </div>
        </div>
      </section>

      <section className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_360px]">
        <div id="catalog" className="fade-up rounded-[2rem] border border-line bg-white p-6">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
            <div>
              <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Catalog</div>
              <h2 className="mt-2 text-2xl font-semibold text-slate-950">
                {selectedCategory === "All" ? "Home collection" : selectedCategory}
              </h2>
              <p className="mt-2 text-sm leading-6 text-slate-600">{categoryDescription}</p>
            </div>

            <div className="-mx-1 overflow-x-auto px-1 pb-1">
              <div className="flex min-w-max flex-nowrap gap-2">
              <button
                className={`h-10 min-w-[104px] shrink-0 rounded-full border px-4 py-2 text-sm font-medium whitespace-nowrap transition ${
                  selectedCategory === "All"
                    ? "border-ink bg-ink text-white"
                    : "border-line bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50"
                }`}
                onClick={() => setSelectedCategory("All")}
                type="button"
              >
                All
              </button>
              {categories.map((category) => (
                <button
                  key={category.name}
                  className={`h-10 min-w-[104px] shrink-0 rounded-full border px-4 py-2 text-sm font-medium whitespace-nowrap transition ${
                    selectedCategory === category.name
                      ? "border-ink bg-ink text-white"
                      : "border-line bg-white text-slate-600 hover:border-slate-300 hover:bg-slate-50"
                  }`}
                  onClick={() => setSelectedCategory(category.name)}
                  type="button"
                >
                  {category.name}
                </button>
              ))}
              </div>
            </div>
          </div>

          <div className="mt-6 grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {visibleProducts.map((product) => (
              <article
                key={product.sku}
                className="soft-press fade-up flex h-full flex-col overflow-hidden rounded-[1.75rem] border border-line bg-white"
              >
                <div className="relative aspect-[4/4.5] overflow-hidden bg-slate-100">
                  <img
                    alt={product.name}
                    className="h-full w-full object-cover transition duration-500 ease-out hover:scale-[1.02]"
                    loading="lazy"
                    src={product.imageUrl}
                  />
                  {product.badge ? (
                    <span
                      className={`absolute left-4 top-4 rounded-full px-3 py-1 text-xs font-semibold tracking-[0.02em] ${badgeClassName(product.badge)}`}
                    >
                      {product.badge}
                    </span>
                  ) : null}
                </div>

                <div className="flex flex-1 flex-col p-5">
                  <div className="text-xs uppercase tracking-[0.18em] text-slate-400">{product.category}</div>
                  <div className="mt-2 flex min-h-[60px] items-start justify-between gap-4">
                    <h3 className="pr-2 text-lg font-semibold leading-6 text-slate-950">{product.name}</h3>
                    <div className="shrink-0 text-right text-sm font-medium text-slate-950">{formatCurrency(product.price)}</div>
                  </div>
                  <p className="mt-3 min-h-[72px] text-sm leading-6 text-slate-600">{product.description}</p>
                  <div className="mt-4 flex items-center justify-between gap-3 text-sm text-slate-500">
                    <span>{product.stockLabel}</span>
                    <span className="shrink-0">{product.rating.toFixed(1)} · {product.reviewCount}</span>
                  </div>
                  <div className="mt-auto flex min-h-[56px] items-end justify-between gap-3 pt-5">
                    <div className="min-w-0 text-sm text-slate-500">{product.shipsBy}</div>
                    <button
                      className="min-h-11 min-w-[118px] rounded-full bg-ink px-4 py-2.5 text-sm font-medium text-white whitespace-nowrap"
                      onClick={() => addToCart(product)}
                      type="button"
                    >
                      Add to cart
                    </button>
                  </div>
                </div>
              </article>
            ))}
          </div>
        </div>

        <aside className="fade-up sticky top-24 h-fit rounded-[2rem] border border-line bg-white p-6">
          <div className="flex items-end justify-between gap-4">
            <div>
              <div className="text-xs uppercase tracking-[0.22em] text-slate-500">Cart</div>
              <h2 className="mt-2 text-2xl font-semibold text-slate-950">Your order</h2>
            </div>
            <div className="rounded-full bg-slate-100 px-3 py-1 text-xs font-medium text-slate-700">
              {cartCount} item{cartCount === 1 ? "" : "s"}
            </div>
          </div>

          {cartItems.length === 0 ? (
            <div className="mt-6 rounded-[1.5rem] border border-dashed border-line px-5 py-8 text-sm leading-6 text-slate-500">
              Your cart is empty. Add a few pieces from the collection to continue to checkout.
            </div>
          ) : (
            <div className="mt-6 space-y-4">
              {cartItems.map((line) => (
                <div key={`${line.sku}-${line.finish}`} className="fade-in rounded-[1.5rem] border border-line p-4">
                  <div className="flex items-start gap-3">
                    <img
                      alt={line.product.name}
                      className="h-20 w-20 rounded-2xl object-cover"
                      src={line.product.imageUrl}
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <div className="font-medium text-slate-950">{line.product.name}</div>
                          <div className="mt-1 text-sm text-slate-500">{line.finish}</div>
                        </div>
                        <div className="text-sm font-medium text-slate-950">
                          {formatCurrency(line.product.price * line.quantity)}
                        </div>
                      </div>

                      <div className="mt-4 flex items-center justify-between gap-3">
                        <div className="inline-flex h-10 items-center gap-2 rounded-full border border-line px-3 py-1.5 text-sm text-slate-700">
                          <button
                            className="flex h-6 w-6 items-center justify-center rounded-full text-base leading-none hover:bg-slate-100"
                            onClick={() => updateQuantity(line.sku, line.finish, -1)}
                            type="button"
                          >
                            −
                          </button>
                          <span className="min-w-4 text-center">{line.quantity}</span>
                          <button
                            className="flex h-6 w-6 items-center justify-center rounded-full text-base leading-none hover:bg-slate-100"
                            onClick={() => updateQuantity(line.sku, line.finish, 1)}
                            type="button"
                          >
                            +
                          </button>
                        </div>
                        <div className="text-xs text-slate-500">{line.product.shipsBy}</div>
                      </div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}

          <div className="mt-6 rounded-[1.5rem] bg-slate-50 p-4">
            <div className="space-y-3 text-sm">
              <div className="flex items-center justify-between">
                <span className="text-slate-500">Subtotal</span>
                <span className="font-medium text-slate-950">{formatCurrency(subtotal)}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-500">Shipping</span>
                <span className="font-medium text-slate-950">{shipping === 0 ? "Free" : formatCurrency(shipping)}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-500">Estimated tax</span>
                <span className="font-medium text-slate-950">{formatCurrency(tax)}</span>
              </div>
              <div className="flex items-center justify-between border-t border-line pt-3 text-base">
                <span className="font-medium text-slate-950">Total</span>
                <span className="font-semibold text-slate-950">{formatCurrency(total)}</span>
              </div>
            </div>
          </div>

          <button
            className="mt-5 min-h-12 w-full rounded-full bg-ink px-5 py-3 text-sm font-medium text-white transition disabled:cursor-not-allowed disabled:bg-slate-300"
            disabled={cartItems.length === 0}
            onClick={openCheckout}
            type="button"
          >
            Continue to checkout
          </button>
          <div className="mt-3 text-center text-sm text-slate-500">
            Secure payment details are reviewed before the order is submitted.
          </div>
        </aside>
      </section>

      <button
        aria-label="Open support"
        className="soft-press fixed bottom-6 right-6 z-20 flex h-14 w-14 items-center justify-center rounded-full bg-ink text-white shadow-[0_20px_40px_rgba(15,23,42,0.2)]"
        onClick={() => setSupportOpen(true)}
        type="button"
      >
        <svg aria-hidden="true" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="1.8" viewBox="0 0 24 24">
          <path d="M8 10.5h8M8 14h5.5" strokeLinecap="round" strokeLinejoin="round" />
          <path
            d="M7.5 19.25 4.75 21v-4.03C3.67 15.76 3 14.21 3 12.5 3 8.36 7.03 5 12 5s9 3.36 9 7.5-4.03 7.5-9 7.5c-1.59 0-3.08-.34-4.5-.75Z"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </button>

      {checkoutOpen ? (
        <div className="fade-in fixed inset-0 z-30 flex items-center justify-center bg-slate-950/24 p-4 sm:p-6">
          <div className="fade-up w-full max-w-xl rounded-[2rem] border border-line bg-white p-5 shadow-[0_24px_80px_rgba(15,23,42,0.18)] sm:p-6">
            <div className="flex items-start justify-between gap-4">
              <div>
                <div className="eyebrow">Checkout</div>
                <div className="mt-2 text-2xl font-semibold text-slate-950">
                  {checkoutStage === "details"
                    ? "Payment details"
                    : checkoutStage === "processing"
                      ? "Authorizing payment"
                      : checkoutStage === "gateway"
                        ? "Contacting payment gateway"
                        : "Payment failed"}
                </div>
                <p className="mt-2 text-sm leading-6 text-slate-600">
                  {checkoutStage === "details"
                    ? "Review the order and confirm payment to place it securely."
                    : checkoutStage === "processing"
                      ? "We are securely preparing the payment request."
                      : checkoutStage === "gateway"
                        ? "The gateway is responding slower than expected."
                        : "The payment gateway returned a 505 error before the order could be placed."}
                </p>
              </div>
              <button className="text-sm font-medium text-slate-500" onClick={() => setCheckoutOpen(false)} type="button">
                Close
              </button>
            </div>

            {checkoutStage === "details" ? (
              <div className="mt-6 grid gap-6 lg:grid-cols-[minmax(0,1fr)_220px]">
                <div className="space-y-4">
                  <label className="block">
                    <span className="mb-2 block text-sm font-medium text-slate-700">Cardholder name</span>
                    <input
                      className="h-11 w-full rounded-2xl border border-line px-4 text-sm outline-none transition focus:border-slate-400"
                      defaultValue="Taylor Nguyen"
                      type="text"
                    />
                  </label>
                  <label className="block">
                    <span className="mb-2 block text-sm font-medium text-slate-700">Card number</span>
                    <input
                      className="h-11 w-full rounded-2xl border border-line px-4 text-sm outline-none transition focus:border-slate-400"
                      defaultValue="4242 4242 4242 4242"
                      inputMode="numeric"
                      type="text"
                    />
                  </label>
                  <div className="grid gap-4 sm:grid-cols-2">
                    <label className="block">
                      <span className="mb-2 block text-sm font-medium text-slate-700">Expiry</span>
                      <input
                        className="h-11 w-full rounded-2xl border border-line px-4 text-sm outline-none transition focus:border-slate-400"
                        defaultValue="08 / 29"
                        type="text"
                      />
                    </label>
                    <label className="block">
                      <span className="mb-2 block text-sm font-medium text-slate-700">Security code</span>
                      <input
                        className="h-11 w-full rounded-2xl border border-line px-4 text-sm outline-none transition focus:border-slate-400"
                        defaultValue="481"
                        inputMode="numeric"
                        type="text"
                      />
                    </label>
                  </div>
                  <label className="block">
                    <span className="mb-2 block text-sm font-medium text-slate-700">Email receipt</span>
                    <input
                      className="h-11 w-full rounded-2xl border border-line px-4 text-sm outline-none transition focus:border-slate-400"
                      defaultValue="taylor@luma-home.com"
                      type="email"
                    />
                  </label>
                </div>

                <div className="rounded-[1.5rem] bg-slate-50 p-4">
                  <div className="eyebrow">Order summary</div>
                  <div className="mt-4 space-y-3 text-sm">
                    {cartItems.map((line) => (
                      <div key={`summary-${line.sku}-${line.finish}`} className="flex items-start justify-between gap-3">
                        <div className="min-w-0">
                          <div className="font-medium text-slate-900">{line.product.name}</div>
                          <div className="text-slate-500">
                            {line.quantity} × {line.finish}
                          </div>
                        </div>
                        <div className="shrink-0 font-medium text-slate-900">
                          {formatCurrency(line.product.price * line.quantity)}
                        </div>
                      </div>
                    ))}
                  </div>
                  <div className="mt-4 border-t border-line pt-4 text-sm">
                    <div className="flex items-center justify-between text-slate-600">
                      <span>Total</span>
                      <span className="font-semibold text-slate-950">{formatCurrency(total)}</span>
                    </div>
                  </div>
                  <button
                    className="mt-5 min-h-11 w-full rounded-full bg-ink px-4 py-2.5 text-sm font-medium text-white"
                    onClick={() => setCheckoutStage("processing")}
                    type="button"
                  >
                    Pay {formatCurrency(total)}
                  </button>
                </div>
              </div>
            ) : (
              <div className="mt-8">
                <div className="rounded-[1.75rem] border border-line bg-slate-50 px-6 py-8">
                  {checkoutStage === "processing" ? (
                    <div className="flex flex-col items-center text-center">
                      <div className="h-12 w-12 animate-spin rounded-full border-4 border-slate-200 border-t-slate-900" />
                      <div className="mt-5 text-lg font-semibold text-slate-950">Processing payment</div>
                      <p className="mt-2 max-w-sm text-sm leading-6 text-slate-600">
                        Sending card details to the secure payment processor and reserving inventory.
                      </p>
                    </div>
                  ) : checkoutStage === "gateway" ? (
                    <div className="flex flex-col items-center text-center">
                      <div className="rounded-full bg-sky-100 px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-sky-700">
                        Payment gateway
                      </div>
                      <div className="mt-5 text-lg font-semibold text-slate-950">Waiting for authorization</div>
                      <p className="mt-2 max-w-sm text-sm leading-6 text-slate-600">
                        The order is being handed off to the external processor. This is taking longer than expected.
                      </p>
                      <div className="mt-6 w-full max-w-sm rounded-2xl border border-slate-200 bg-white px-4 py-4 text-left text-sm text-slate-600">
                        <div className="flex items-center justify-between">
                          <span>Gateway</span>
                          <span className="font-medium text-slate-900">pay-core-us-east</span>
                        </div>
                        <div className="mt-2 flex items-center justify-between">
                          <span>Reference</span>
                          <span className="font-medium text-slate-900">PMT-505-2148</span>
                        </div>
                      </div>
                    </div>
                  ) : (
                    <div className="flex flex-col items-center text-center">
                      <div className="flex h-16 w-16 items-center justify-center rounded-full bg-rose-100 text-3xl">
                        !
                      </div>
                      <div className="mt-5 rounded-full bg-rose-100 px-3 py-1 text-xs font-medium uppercase tracking-[0.18em] text-rose-700">
                        Error 505
                      </div>
                      <div className="mt-4 text-lg font-semibold text-slate-950">Payment gateway unavailable</div>
                      <p className="mt-2 max-w-md text-sm leading-6 text-slate-600">
                        The request could not be completed because the payment processor returned a 505 response.
                        Try again or open support with the order context.
                      </p>
                      <div className="mt-6 rounded-2xl border border-dashed border-rose-200 bg-rose-50 px-5 py-4 text-sm text-rose-800">
                        Authorization timed out before the payment gateway completed the request.
                      </div>
                      <div className="mt-6 flex flex-wrap justify-center gap-2">
                        <button
                          className="rounded-full bg-slate-950 px-4 py-2 text-sm font-medium text-white"
                          onClick={() => {
                            setPaymentFailed(false);
                            setCheckoutStage("details");
                          }}
                          type="button"
                        >
                          Try again
                        </button>
                        <button
                          className="rounded-full border border-line px-4 py-2 text-sm font-medium text-slate-700"
                          onClick={() => {
                            setCheckoutOpen(false);
                            setSupportOpen(true);
                          }}
                          type="button"
                        >
                          Open support
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      ) : null}

      {supportOpen ? (
        <div
          className="fade-in fixed inset-0 z-30 flex items-end justify-end bg-slate-950/20 p-4 sm:p-6"
          onClick={() => setSupportOpen(false)}
        >
          <div
            className="fade-up flex h-[min(720px,calc(100vh-2rem))] w-full max-w-xl flex-col overflow-hidden rounded-[2rem] border border-line bg-white p-4 shadow-[0_24px_80px_rgba(15,23,42,0.18)] sm:h-[min(760px,calc(100vh-3rem))] sm:p-5"
            onClick={(event) => event.stopPropagation()}
          >
            <div className="flex items-center justify-end">
              <button className="text-sm font-medium text-slate-500" onClick={() => setSupportOpen(false)} type="button">
                Close
              </button>
            </div>
            <div className="mt-3 min-h-0 flex-1 overflow-hidden">
              <SupportAssistant compact initialMessage={initialMessage} />
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}

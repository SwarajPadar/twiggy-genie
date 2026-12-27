
import { useEffect, useMemo, useState } from "react";
import {
  Home, Utensils, Heart, MessageCircle, History, CircleHelp,
  Search, Bell, ShoppingBag, MapPin, Plus, Minus, Trash2,
  Sparkles, Send, ArrowRight, Clock, Star, X, Leaf
} from "lucide-react";
import Auth from "./Auth";
import "./App.css";

const API =
  import.meta.env.VITE_API_BASE_URL || "https://twiggy-genie-a9dw.onrender.com";;

const navigation = [
  { label: "Overview", icon: Home },
  { label: "Food Order", icon: Utensils },
  { label: "Favourites", icon: Heart },
  { label: "Messages", icon: MessageCircle },
  { label: "Order History", icon: History }
];

function App() {
  const [restaurants, setRestaurants] = useState([]);
  const [dishes, setDishes] = useState([]);
  const [cart, setCart] = useState([]);
  const [search, setSearch] = useState("");
  const [activeCategory, setActiveCategory] = useState("All");
  const [activePage, setActivePage] = useState("Overview");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [orders, setOrders] = useState([]);
  const [ordersLoading, setOrdersLoading] = useState(false);
  const [ordersError, setOrdersError] = useState("");
  const [expandedOrder, setExpandedOrder] = useState(null);
  const [trackingOrder, setTrackingOrder] = useState(null);
  const [trackingLoading, setTrackingLoading] = useState(false);
  const [trackingError, setTrackingError] = useState("");
  const [checkoutOpen, setCheckoutOpen] = useState(false);
  const [checkoutLoading, setCheckoutLoading] = useState(false);
  const [orderPreview, setOrderPreview] = useState(null);
  const [confirmedOrder, setConfirmedOrder] = useState(null);
  const [authToken, setAuthToken] = useState(
    () => localStorage.getItem("twiggy_token")
  );
  const [currentUser, setCurrentUser] = useState(null);
  const [authLoading, setAuthLoading] = useState(true);

  const handleLogin = (data) => {
  // Start a fresh chat for every login.
  setChatMessages([
    {
      role: "assistant",
      text: "Hi! I'm your Twiggy Genie. What delicious food are you craving today?"
    }
  ]);

  setChatInput("");
  setChatOpen(false);

  localStorage.setItem("twiggy_token", data.access_token);
  setAuthToken(data.access_token);
  setCurrentUser(data.user);
};

  const handleLogout = () => {
  localStorage.removeItem("twiggy_token");

  setAuthToken(null);
  setCurrentUser(null);

  // Clear account-specific and temporary data.
  setCart([]);
  setOrders([]);
  setOrderPreview(null);
  setConfirmedOrder(null);

  // Clear AI chat when logging out.
  setChatMessages([
    {
      role: "assistant",
      text: "Hi! I'm your Twiggy Genie. What delicious food are you craving today?"
    }
  ]);

  setChatInput("");
  setChatOpen(false);

  setActivePage("Overview");
};
  const authHeaders = (extraHeaders = {}) => ({
    ...extraHeaders,
    Authorization: `Bearer ${authToken}`
  });
  const [customerName, setCustomerName] = useState("Test Customer");
  const [deliveryAddress, setDeliveryAddress] = useState("");
  const [deliveryCity, setDeliveryCity] = useState("Pune");
  const [chatOpen, setChatOpen] = useState(false);
  const [chatInput, setChatInput] = useState("");
  const [chatMessages, setChatMessages] = useState([
    {
      role: "assistant",
      text: "Hi! I'm your Twiggy Genie. What delicious food are you craving today?"
    }
  ]);

  useEffect(() => {
    async function verifySession() {
      if (!authToken) {
        setAuthLoading(false);
        return;
      }

      try {
        const response = await fetch(`${API}/api/auth/me`, {
          headers: {
            Authorization: `Bearer ${authToken}`
          }
        });

        if (!response.ok) {
          throw new Error("Session expired");
        }

        const user = await response.json();

        setCurrentUser(user);
        setCustomerName(user.customer_name);
        setDeliveryAddress(user.delivery_address || "");
        setDeliveryCity(user.city || "");

        await Promise.all([
          loadDashboard(),
          loadCart()
        ]);

      } catch (error) {
        localStorage.removeItem("twiggy_token");
        setAuthToken(null);
        setCurrentUser(null);
      } finally {
        setAuthLoading(false);
      }
    }

    verifySession();
  }, [authToken]);

  async function loadDashboard() {
    setLoading(true);
    setError("");

    try {
      const response = await fetch(
  `${API}/api/restaurants?city=Pune`,
  {
    headers: authHeaders()
  }
);

      if (!response.ok) {
        throw new Error("Could not load restaurants.");
      }

      const data = await response.json();
      setRestaurants(data.restaurants || []);

      // Load menus from the first eight open restaurants.
      const menuResults = await Promise.all(
        (data.restaurants || []).slice(0, 8).map(async (restaurant) => {
          const menuResponse = await fetch(
            `${API}/api/restaurants/${restaurant.id}/menu`,
            {
              headers: authHeaders()
            }
          );

          if (!menuResponse.ok) return [];

          const menuData = await menuResponse.json();

          return (menuData.dishes || []).map((dish) => ({
            ...dish,
            restaurant_name: restaurant.name,
            restaurant_id: restaurant.id,
            cuisine: restaurant.cuisine
          }));
        })
      );

      setDishes(menuResults.flat());
    } catch (err) {
      setError(
        "Unable to connect to Twiggy Genie backend. Check that FastAPI is running."
      );
    } finally {
      setLoading(false);
    }
  }

  async function loadCart() {
    try {
      const response = await fetch(`${API}/api/cart`, {
        headers: authHeaders()
      });

      if (!response.ok) {
        if (response.status === 401) {
          handleLogout();
        }
        return;
      }

      const data = await response.json();
      setCart(data.items || []);
    } catch {
      console.log("Cart could not be loaded.");
    }
  }

  async function addToCart(dish) {
    try {
      const response = await fetch(`${API}/api/cart/items`, {
        method: "POST",
        headers: authHeaders({
          "Content-Type": "application/json"
        }),
        body: JSON.stringify({
          dish_id: dish.id,
          quantity: 1
        })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to add item.");
      }

      await loadCart();
    } catch (err) {
      alert(err.message);
    }
  }

  async function previewCheckout(e) {
    e.preventDefault();

    setCheckoutLoading(true);
    setOrderPreview(null);
    setConfirmedOrder(null);

    try {
      const response = await fetch(`${API}/api/orders/preview`, {
        method: "POST",
        headers: authHeaders({
          "Content-Type": "application/json"
        }),
        body: JSON.stringify({
          customer_name: customerName,
          delivery_address: deliveryAddress,
          city: deliveryCity
        })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to preview order.");
      }

      if (!data.confirmation_id) {
        throw new Error(
          "Checkout preview did not return a confirmation ID. Please try again."
        );
      }

      setOrderPreview(data);
    } catch (error) {
      alert(error.message);
    } finally {
      setCheckoutLoading(false);
    }
  }



  async function confirmCheckout() {
    if (!orderPreview?.confirmation_id) {
      alert("Please preview your order again.");
      return;
    }

    const requiresAdditionalConfirmation =
      Number(orderPreview.total) > 2000;

    if (requiresAdditionalConfirmation) {
      const approved = window.confirm(
        `Your order total is ₹${orderPreview.total}, which exceeds ₹2,000.\n\nDo you explicitly approve placing this order?`
      );

      if (!approved) return;
    }

    setCheckoutLoading(true);

    try {
      const response = await fetch(`${API}/api/orders`, {
        method: "POST",
        headers: authHeaders({
          "Content-Type": "application/json"
        }),
        body: JSON.stringify({
  confirmation_id: orderPreview.confirmation_id,
  customer_approved: true,
  additional_confirmation: requiresAdditionalConfirmation
})
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Unable to place order."
        );
      }

      setConfirmedOrder(data);
      setOrderPreview(null);

      await loadCart();

    } catch (error) {
      alert(error.message);
    } finally {
      setCheckoutLoading(false);
    }
  }


  async function loadOrders() {
    setOrdersLoading(true);
    setOrdersError("");

    try {
      const response = await fetch(`${API}/api/orders`, {
        headers: authHeaders()
      });
      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to load orders.");
      }

      setOrders(data.orders || []);
    } catch (error) {
      setOrdersError(error.message);
    } finally {
      setOrdersLoading(false);
    }
  }


  async function trackOrder(orderId) {
    setTrackingLoading(true);
    setTrackingError("");
    setTrackingOrder(null);

    try {
      const response = await fetch(
        `${API}/api/orders/${orderId}`,
        {
          headers: authHeaders()
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to track order.");
      }

      setTrackingOrder(data);
    } catch (error) {
      setTrackingError(error.message);
    } finally {
      setTrackingLoading(false);
    }
  }

  async function cancelOrder(orderId) {
    const confirmed = window.confirm(
      `Are you sure you want to cancel order ${orderId}?`
    );

    if (!confirmed) return;

    try {
      const response = await fetch(
        `${API}/api/orders/${orderId}/cancel`,
        {
          method: "POST",
          headers: authHeaders({
            "Content-Type": "application/json"
          }),
          body: JSON.stringify({
            reason: "Customer requested cancellation"
          })
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Unable to cancel order.");
      }

      await loadOrders();
      alert("Order cancelled successfully.");
    } catch (error) {
      alert(error.message);
    }
  }


  async function sendChat() {
    if (!chatInput.trim()) return;

    const question = chatInput.trim();

    const history = chatMessages
    .filter((item) => ["user", "assistant"].includes(item.role))
    .slice(-12);

    setChatMessages((prev) => [
      ...prev,
      { role: "user", text: question }
    ]);

    setChatInput("");

    setChatMessages((prev) => [
      ...prev,
      { role: "assistant", text: "Thinking..." }
    ]);

    try {
      const response = await fetch(`${API}/api/chat`, {
        method: "POST",
        headers: authHeaders({
          "Content-Type": "application/json"
        }),
        body: JSON.stringify({
          message: question,
          history: history,
          profile: {
            customer_name: customerName,
            city: deliveryCity,
            delivery_address: deliveryAddress.trim() || null
          }
        })
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "AI request failed");
      }

      setChatMessages((prev) => [
        ...prev.slice(0, -1),
        { role: "assistant", text: data.reply }
      ]);

      // Refresh the dashboard cart after every AI response.
      await loadCart();

    } catch (error) {
      setChatMessages((prev) => [
        ...prev.slice(0, -1),
        {
          role: "assistant",
          text: `Sorry, something went wrong: ${error.message}`
        }
      ]);
    }
  }


  const categories = useMemo(() => {
    const unique = [...new Set(restaurants.map((r) => r.cuisine))];
    return ["All", ...unique];
  }, [restaurants]);

  const filteredDishes = dishes.filter((dish) => {
    const matchesSearch =
      dish.name.toLowerCase().includes(search.toLowerCase()) ||
      dish.restaurant_name.toLowerCase().includes(search.toLowerCase());

    const matchesCategory =
      activeCategory === "All" || dish.cuisine === activeCategory;

    return matchesSearch && matchesCategory;
  });

  const total = cart.reduce(
    (sum, item) => sum + item.total_price,
    0
  );
  if (authLoading) {
    return (
      <div className="auth-loading">
        <p>Preparing your Twiggy Genie experience...</p>
      </div>
    );
  }

  if (!currentUser) {
    return <Auth onLogin={handleLogin} />;
  }
  return (
    <div className="dashboard">

      {/* LEFT SIDEBAR */}
      <aside className="sidebar">
        <div className="logo">
          <div className="logo-mark"><Leaf size={24} /></div>
          <span>Twiggy<span className="logo-orange">Genie</span></span>
        </div>

        <div className="sidebar-label">MENU</div>

        <nav>
          {navigation.map(({ label, icon: Icon }) => (
            <button
              key={label}
              className={`nav-item ${activePage === label ? "active" : ""}`}
              onClick={() => {
                setActivePage(label);

                if (label === "Order History") {
                  loadOrders();
                }
              }}
            >
              <Icon size={19} />
              <span>{label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-bottom">
          <button className="nav-item">
            <CircleHelp size={19} />
            <span>Help & Support</span>
          </button>

          <div className="sidebar-promo">
            <Sparkles size={23} />
            <strong>Meet your AI Genie!</strong>
            <p>Let AI help you discover your next favourite meal.</p>
            <button onClick={() => setChatOpen(true)}>Chat now</button>
          </div>
        </div>
      </aside>

      {/* MAIN CONTENT */}
      <main className="content">

        {/* TOP BAR */}
        <header className="topbar">
          <div>
            <p className="eyebrow">GOOD FOOD, GOOD MOOD</p>
            <h2>Welcome back! 👋</h2>
          </div>

          <div className="topbar-actions">
            <div className="location-pill">
              <MapPin size={17} />
              {currentUser?.city || "India"}
            </div>

            <button className="icon-button" aria-label="Notifications">
              <Bell size={20} />
            </button>

            <div className="profile-avatar">
              {currentUser?.customer_name?.charAt(0).toUpperCase() || "U"}
            </div>

            <button
              className="logout-button"
              onClick={handleLogout}
            >
              Logout
            </button>
          </div>
        </header>
        {activePage !== "Order History" && (
          <>
            {/* SEARCH */}
            <div className="search-bar">
              <Search size={20} />
              <input
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="Search dishes or restaurants..."
              />
              {search && (
                <button onClick={() => setSearch("")}>
                  <X size={17} />
                </button>
              )}
            </div>

            {/* PROMO BANNER */}
            <section className="hero-banner">
              <div className="hero-copy">
                <span className="hero-tag">YOUR FOOD, YOUR WAY</span>
                <h1>Good food.<br />Great mood.</h1>
                <p>Discover delicious meals and let your Genie find the perfect bite.</p>
                <button onClick={() =>
                  document.getElementById("popular-dishes")?.scrollIntoView({
                    behavior: "smooth"
                  })
                }>
                  Explore dishes <ArrowRight size={17} />
                </button>
              </div>
              <div className="hero-decoration">🍜</div>
              <div className="hero-circle"></div>
            </section>

            {/* CATEGORIES */}
            <section className="section">
              <div className="section-title">
                <div>
                  <h2>Explore Categories</h2>
                  <p>Choose what you're craving</p>
                </div>
              </div>

              <div className="category-list">
                {categories.map((category) => (
                  <button
                    key={category}
                    className={`category-chip ${activeCategory === category ? "selected" : ""
                      }`}
                    onClick={() => setActiveCategory(category)}
                  >
                    {category}
                  </button>
                ))}
              </div>
            </section>

            {/* POPULAR DISHES */}
            <section className="section" id="popular-dishes">
              <div className="section-title">
                <div>
                  <h2>Popular Dishes</h2>
                  <p>Fresh choices from our restaurant partners</p>
                </div>
                <span className="result-count">{filteredDishes.length} dishes</span>
              </div>

              {loading ? (
                <div className="empty-state">Loading delicious food...</div>
              ) : error ? (
                <div className="error-state">
                  {error}
                  <button onClick={loadDashboard}>Try again</button>
                </div>
              ) : filteredDishes.length === 0 ? (
                <div className="empty-state">No dishes found. Try another search.</div>
              ) : (
                <div className="dish-grid">
                  {filteredDishes.slice(0, 12).map((dish) => (
                    <article className="dish-card" key={dish.id}>
                      <div className="dish-visual">
                        <span className={`food-type ${dish.veg_type}`}>
                          {dish.veg_type === "veg" ? "VEG" :
                            dish.veg_type === "egg" ? "EGG" : "NON-VEG"}
                        </span>
                        <span className="dish-emoji">🍽️</span>
                      </div>

                      <div className="dish-info">
                        <div className="dish-restaurant">{dish.restaurant_name}</div>
                        <h3>{dish.name}</h3>
                        <div className="dish-meta">
                          <span><Star size={14} fill="currentColor" /> {dish.rating}</span>
                          <span>
  <Clock size={14} />
  {dish.delivery_eta_minutes != null
    ? `${dish.delivery_eta_minutes} min delivery`
    : "ETA unavailable"}
</span>
                        </div>
                        <div className="dish-footer">
                          <strong>₹{dish.price}</strong>
                          <button
                            className="add-button"
                            onClick={() => addToCart(dish)}
                            aria-label={`Add ${dish.name} to cart`}
                          >
                            <Plus size={18} />
                          </button>
                        </div>
                      </div>
                    </article>
                  ))}
                </div>
              )}
            </section>

            {/* RESTAURANTS */}
            <section className="section">
              <div className="section-title">
                <div>
                  <h2>Restaurants Near You</h2>
                  <p>{restaurants.length} open restaurants in Pune</p>
                </div>
              </div>

              <div className="restaurant-strip">
                {restaurants.slice(0, 6).map((restaurant) => (
                  <div className="restaurant-mini" key={restaurant.id}>
                    <div className="restaurant-symbol">🍴</div>
                    <div>
                      <strong>{restaurant.name}</strong>
                      <p>{restaurant.cuisine} · ⭐ {restaurant.rating}</p>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          </>
        )}

        {activePage === "Order History" && (
          <section className="section order-history-page">

            <div className="section-title">
              <div>
                <h2>Your Order History</h2>
                <p>All your previously placed orders</p>
              </div>

              <button
                className="back-button"
                onClick={loadOrders}
                disabled={ordersLoading}
              >
                {ordersLoading ? "Refreshing..." : "Refresh Orders"}
              </button>
            </div>

            {ordersLoading ? (
              <div className="empty-state">Loading your orders...</div>
            ) : ordersError ? (
              <div className="error-state">
                {ordersError}
                <button onClick={loadOrders}>Try again</button>
              </div>
            ) : orders.length === 0 ? (
              <div className="empty-state">
                <ShoppingBag size={35} />
                <h3>No orders yet</h3>
                <p>Your confirmed orders will appear here.</p>
              </div>
            ) : (
              <div className="order-history-list">

                {orders.map((order) => (
                  <article className="history-order-card" key={order.order_id}>

                    <div className="history-order-top">
                      <div>
                        <span className="history-label">ORDER ID</span>
                        <h3>{order.order_id}</h3>
                        <p>
                          {order.created_at
                            ? new Date(order.created_at).toLocaleString()
                            : "Date unavailable"}
                        </p>
                      </div>

                      <span className={`order-status ${order.status.toLowerCase()}`}>
                        {order.status}
                      </span>
                    </div>
                    <button
                      className="track-order-button"
                      onClick={() => trackOrder(order.order_id)}
                      disabled={trackingLoading}
                    >
                      <MapPin size={16} />
                      {trackingLoading ? "Loading..." : "Track Order"}
                    </button>

                    {trackingOrder?.order_id === order.order_id && (
                      <div className="tracking-panel">

                        <div className="tracking-panel-heading">
                          <div>
                            <h3>Delivery Tracking</h3>
                            <p>Order {trackingOrder.order_id}</p>
                          </div>

                          <button
                            className="tracking-refresh"
                            onClick={() => trackOrder(order.order_id)}
                            disabled={trackingLoading}
                          >
                            <Clock size={15} />
                            Refresh
                          </button>
                        </div>

                        {trackingError && (
                          <p className="tracking-error">{trackingError}</p>
                        )}

                        {trackingOrder.status === "CANCELLED" ? (
                          <div className="tracking-cancelled">
                            <X size={20} />
                            <strong>This order has been cancelled.</strong>
                            <p>{trackingOrder.cancellation_reason}</p>
                          </div>
                        ) : (
                          <>
                            {(() => {

                              const stages = [
                                {
                                  key: "PLACED",
                                  label: "Order Placed",
                                  detail: "Your order has been received."
                                },
                                {
                                  key: "ACCEPTED",
                                  label: "Order Accepted",
                                  detail: "The restaurant has accepted your order."
                                },
                                {
                                  key: "PREPARING",
                                  label: "Restaurant Preparing",
                                  detail: "Your food is being prepared."
                                },
                                {
                                  key: "OUT_FOR_DELIVERY",
                                  label: "Out for Delivery",
                                  detail: "Your order is on its way."
                                },
                                {
                                  key: "DELIVERED",
                                  label: "Delivered",
                                  detail: "Your order has arrived."
                                }
                              ];

                              const history = trackingOrder.status_history || [];


                              const currentIndex = stages.findIndex(
                                (stage) => stage.key === trackingOrder.status
                              );
                              return (
                                <div className="tracking-timeline">
                                  {stages.map((stage, index) => {
                                    const completed = index <= currentIndex;
                                    const current = index === currentIndex;

                                    return (
                                      <div
                                        className={`tracking-stage ${completed ? "completed" : ""} ${current ? "current" : ""}`}
                                        key={stage.key}
                                      >
                                        <div className="tracking-stage-marker">
                                          {completed ? "✓" : index + 1}
                                        </div>

                                        <div className="tracking-stage-content">

                                          <strong>{stage.label}</strong>
                                          <p>{stage.detail}</p>

                                          {(() => {
                                            const record = history.find(
                                              (item) => item.status === stage.key
                                            );

                                            return (
                                              <span className="tracking-timestamp">
                                                <Clock size={12} />
                                                {record?.changed_at
                                                  ? new Date(record.changed_at).toLocaleString("en-IN", {
                                                    day: "2-digit",
                                                    month: "short",
                                                    year: "numeric",
                                                    hour: "2-digit",
                                                    minute: "2-digit"
                                                  })
                                                  : "Not recorded"}
                                              </span>
                                            );
                                          })()}

                                          {current && (
                                            <span className="tracking-current-label">
                                              CURRENT STATUS
                                            </span>
                                          )}
                                        </div>
                                      </div>
                                    );
                                  })}
                                </div>
                              );
                            })()}
                          </>
                        )}

                      </div>
                    )}

                    <div className="history-order-info">
                      <div>
                        <span>Customer</span>
                        <strong>{order.customer_name}</strong>
                      </div>

                      <div>
                        <span>Delivery address</span>
                        <strong>
                          {order.delivery_address}, {order.city}
                        </strong>
                      </div>

                      <div>
                        <span>Total amount</span>
                        <strong>₹{order.total}</strong>
                      </div>
                    </div>

                    <button
                      className="history-details-button"
                      onClick={() =>
                        setExpandedOrder(
                          expandedOrder === order.order_id
                            ? null
                            : order.order_id
                        )
                      }
                    >
                      {expandedOrder === order.order_id
                        ? "Hide Order Details"
                        : `View ${order.items.length} Order Items`}
                    </button>

                    {expandedOrder === order.order_id && (
                      <div className="history-order-items">
                        {order.items.map((item, index) => (
                          <div
                            className="history-item"
                            key={`${item.dish_id}-${index}`}
                          >
                            <div>
                              <strong>{item.dish_name}</strong>
                              <span>
                                {item.dish_id} · Quantity: {item.quantity}
                              </span>
                            </div>

                            <strong>₹{item.total_price}</strong>
                          </div>
                        ))}
                      </div>
                    )}

                    {order.status === "CANCELLED" && (
                      <p className="cancellation-info">
                        Cancellation reason: {order.cancellation_reason}
                      </p>
                    )}

                    {order.status === "PLACED" && (
                      <button
                        className="cancel-order-button"
                        onClick={() => cancelOrder(order.order_id)}
                      >
                        Cancel Order
                      </button>
                    )}

                  </article>
                ))}

              </div>
            )}

          </section>
        )}

      </main>

      {/* RIGHT CART PANEL */}
      <aside className="right-panel">
        <div className="cart-heading">
          <div>
            <p className="eyebrow">YOUR SELECTION</p>
            <h2>My Cart</h2>
          </div>
          <div className="cart-count">{cart.length}</div>
        </div>

        <div className="delivery-card">
          <div className="delivery-icon"><MapPin size={19} /></div>
          <div>
            <span>DELIVERING TO</span>
            <strong>Pune, Maharashtra</strong>
            <p>Update your delivery address at checkout.</p>
          </div>
        </div>

        <div className="cart-items-heading">
          <h3>Order Items</h3>
          <span>{cart.length} items</span>
        </div>

        <div className="cart-items">
          {cart.length === 0 ? (
            <div className="cart-empty">
              <ShoppingBag size={34} />
              <strong>Your cart is empty</strong>
              <p>Add some delicious dishes to get started.</p>
            </div>
          ) : (
            cart.map((item) => (
              <div className="cart-row" key={item.dish_id}>
                <div className="cart-dish-icon">🍽️</div>
                <div className="cart-dish-details">
                  <strong>{item.dish_name}</strong>
                  <span>Qty: {item.quantity}</span>
                </div>
                <strong>₹{item.total_price}</strong>
              </div>
            ))
          )}
        </div>

        <div className="cart-summary">
          <div><span>Subtotal</span><strong>₹{total}</strong></div>
          <div><span>Delivery fee</span><strong>Calculated later</strong></div>
          <div className="cart-total"><span>Total</span><strong>₹{total}</strong></div>
          <button className="checkout-button"
            disabled={cart.length === 0}
            onClick={() => {
              setCheckoutOpen(true);
              setOrderPreview(null);
              setConfirmedOrder(null);
            }}
          >
            Continue to Checkout <ArrowRight size={17} />
          </button>
        </div>

        <div className="secure-note">🔒 Secure ordering experience</div>
      </aside>

      {/* CHECKOUT MODAL */}
      {
        checkoutOpen && (
          <div className="checkout-overlay">
            <div className="checkout-modal">

              <div className="checkout-modal-header">
                <div>
                  <p className="eyebrow">TWIGGY GENIE</p>
                  <h2>
                    {confirmedOrder
                      ? "Order Confirmed!"
                      : orderPreview
                        ? "Review Your Order"
                        : "Delivery Details"}
                  </h2>
                </div>

                <button
                  className="icon-button"
                  onClick={() => setCheckoutOpen(false)}
                >
                  <X size={20} />
                </button>
              </div>

              {confirmedOrder ? (
                <div className="checkout-success">
                  <div className="success-icon">✓</div>
                  <h3>Your order is confirmed!</h3>
                  <p>Your order ID:</p>
                  <strong className="order-id">
                    {confirmedOrder.order_id}
                  </strong>
                  <h2>₹{confirmedOrder.total}</h2>
                  <p>
                    Delivering to {confirmedOrder.delivery_address}
                  </p>
                  <button
                    className="checkout-button"
                    onClick={() => setCheckoutOpen(false)}
                  >
                    Done
                  </button>
                </div>
              ) : !orderPreview ? (
                <form onSubmit={previewCheckout} className="checkout-form">

                  <label>Customer Name</label>
                  <input
                    value={customerName}
                    onChange={(e) => setCustomerName(e.target.value)}
                    required
                  />

                  <label>Delivery Address</label>
                  <textarea
                    value={deliveryAddress}
                    onChange={(e) => setDeliveryAddress(e.target.value)}
                    required
                  />

                  <label>City</label>
                  <input
                    value={deliveryCity}
                    onChange={(e) => setDeliveryCity(e.target.value)}
                    required
                  />

                  <button
                    type="submit"
                    className="checkout-button"
                    disabled={checkoutLoading}
                  >
                    {checkoutLoading ? "Preparing preview..." : "Preview Order"}
                  </button>

                </form>
              ) : (
                <div className="order-review">

                  <div className="review-address">
                    <MapPin size={20} />
                    <div>
                      <strong>Delivery Address</strong>
                      <p>{orderPreview.delivery_address}</p>
                      <p>{orderPreview.city}</p>
                    </div>
                  </div>

                  <h3>Order Items</h3>

                  {orderPreview.items.map((item) => (
                    <div className="review-item" key={item.dish_id}>
                      <div>
                        <strong>{item.dish_name}</strong>
                        <p>Quantity: {item.quantity}</p>
                      </div>
                      <strong>₹{item.total_price}</strong>
                    </div>
                  ))}

                  <div className="review-total">
                    <span>Total Amount</span>
                    <strong>₹{orderPreview.total}</strong>
                  </div>

                  <p className="confirmation-note">
                    Please review your order before confirming.
                  </p>

                  <button
                    className="checkout-button"
                    onClick={confirmCheckout}
                    disabled={checkoutLoading}
                  >
                    {checkoutLoading ? "Placing order..." : "Confirm & Place Order"}
                  </button>

                  <button
                    className="back-button"
                    onClick={() => setOrderPreview(null)}
                    disabled={checkoutLoading}
                  >
                    Change Delivery Details
                  </button>

                </div>
              )}

            </div>
          </div>
        )
      }

      {/* FLOATING AI ASSISTANT */}
      <button
        className="genie-fab"
        onClick={() => setChatOpen(true)}
        aria-label="Open Genie assistant"
      >
        <Sparkles size={23} />
      </button>

      {
        chatOpen && (
          <div className="chat-window">
            <div className="chat-window-header">
              <div>
                <Sparkles size={20} />
                <strong>Your AI Genie</strong>
              </div>
              <button onClick={() => setChatOpen(false)}><X size={20} /></button>
            </div>

            <div className="chat-window-messages">
              {chatMessages.map((msg, index) => (
                <div className={`chat-bubble ${msg.role}`} key={index}>
                  {msg.text}
                </div>
              ))}
            </div>

            <form
              className="chat-window-input"
              onSubmit={(e) => {
                e.preventDefault();
                sendChat();
              }}
            >
              <input
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                placeholder="Ask your Genie..."
              />
              <button type="submit"><Send size={18} /></button>
            </form>
          </div>
        )
      }
    </div >
  );
}

export default App;

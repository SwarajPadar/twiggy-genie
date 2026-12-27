
import { useState } from "react";
import { Utensils, Eye, EyeOff } from "lucide-react";

const API =
  import.meta.env.VITE_API_BASE_URL ||
  "https://twiggy-genie-a9dw.onrender.com";

export default function Auth({ onLogin }) {
  const [mode, setMode] = useState("login");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [locationStatus, setLocationStatus] = useState("");

  const [form, setForm] = useState({
    customer_name: "",
    email: "",
    password: "",
    city: "Pune",
    delivery_address: "",
    delivery_lat: null,
    delivery_lng: null,
    dietary_preference: "veg",
    allergens: "",
    default_budget: 2000
  });

  function updateField(event) {
    const { name, value } = event.target;

    setForm((previous) => ({
      ...previous,
      [name]: value
    }));
  }

  function getCurrentLocation() {
    setLocationStatus("");

    if (!navigator.geolocation) {
      setLocationStatus("Location is not supported by this browser.");
      return;
    }

    navigator.geolocation.getCurrentPosition(
      (position) => {
        setForm((previous) => ({
          ...previous,
          delivery_lat: position.coords.latitude,
          delivery_lng: position.coords.longitude
        }));

        setLocationStatus("Location captured successfully!");
      },
      (err) => {
        if (err.code === 1) {
          setLocationStatus("Location permission was denied.");
        } else if (err.code === 2) {
          setLocationStatus("Your location is currently unavailable.");
        } else {
          setLocationStatus("Location request timed out. Please try again.");
        }
      },
      {
        enableHighAccuracy: true,
        timeout: 15000,
        maximumAge: 60000
      }
    );
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setLoading(true);

    const isRegister = mode === "register";

    const endpoint = isRegister
      ? "/api/auth/register"
      : "/api/auth/login";

    const payload = isRegister
      ? {
        customer_name: form.customer_name.trim(),
        email: form.email.trim(),
        password: form.password,
        city: form.city.trim() || null,
        delivery_address: form.delivery_address.trim() || null,
        delivery_lat: form.delivery_lat,
        delivery_lng: form.delivery_lng,
        dietary_preference: form.dietary_preference,
        allergens: form.allergens
          .split(",")
          .map((item) => item.trim().toLowerCase())
          .filter(Boolean),
        default_budget: Number(form.default_budget)
      }
      : {
        email: form.email.trim(),
        password: form.password
      };

    try {
      const response = await fetch(`${API}${endpoint}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json"
        },
        body: JSON.stringify(payload)
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Authentication failed."
        );
      }

      onLogin(data);

    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-brand">
          <div className="auth-logo">
            <Utensils size={25} />
          </div>
          <h1>Twiggy <span>Genie</span></h1>
          <p>Your personal AI food ordering assistant</p>
        </div>

        <div className="auth-tabs">
          <button
            type="button"
            className={mode === "login" ? "active" : ""}
            onClick={() => {
              setMode("login");
              setError("");
            }}
          >
            Login
          </button>

          <button
            type="button"
            className={mode === "register" ? "active" : ""}
            onClick={() => {
              setMode("register");
              setError("");
            }}
          >
            Create Account
          </button>
        </div>

        <form onSubmit={handleSubmit} className="auth-form">
          {mode === "register" && (
            <>
              <label>Full Name</label>
              <input
                name="customer_name"
                value={form.customer_name}
                onChange={updateField}
                placeholder="Your name"
                minLength={2}
                maxLength={100}
                required
              />
            </>
          )}

          <label>Email Address</label>
          <input
            type="email"
            name="email"
            value={form.email}
            onChange={updateField}
            placeholder="you@example.com"
            required
          />

          <label>Password</label>
          <div className="auth-password">
            <input
              type={showPassword ? "text" : "password"}
              name="password"
              value={form.password}
              onChange={updateField}
              placeholder="Enter your password"
              minLength={mode === "register" ? 8 : undefined}
              required
            />

            <button
              type="button"
              onClick={() => setShowPassword(!showPassword)}
              aria-label="Toggle password visibility"
            >
              {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
            </button>
          </div>

          {mode === "register" && (
            <>
              <label>City</label>
              <input
                name="city"
                value={form.city}
                onChange={updateField}
                placeholder="Your city"
              />

              <label>Delivery Address</label>
              <textarea
                name="delivery_address"
                value={form.delivery_address}
                onChange={updateField}
                placeholder="Enter your complete delivery address"
              />
              <button
                type="button"
                onClick={getCurrentLocation}
                className="back-button"
              >
                Use My Current Location
              </button>

              <p style={{ fontSize: "11px", color: "#777" }}>
                Optional: Allow location access to calculate distance-based delivery estimates.
                Use this when your current location is your delivery location.
              </p>

              {locationStatus && (
                <p style={{ fontSize: "12px", color: "#666" }}>
                  {locationStatus}
                </p>
              )}

              <label>Dietary Preference</label>
              <select
                name="dietary_preference"
                value={form.dietary_preference}
                onChange={updateField}
              >
                <option value="veg">Vegetarian</option>
                <option value="nonveg">Non-vegetarian</option>
                <option value="jain">Jain</option>
              </select>

              <label>Allergens (comma separated)</label>
              <input
                name="allergens"
                value={form.allergens}
                onChange={updateField}
                placeholder="Peanut, dairy, soy"
              />

              <label>Default Budget (₹)</label>
              <input
                type="number"
                name="default_budget"
                value={form.default_budget}
                onChange={updateField}
                min="1"
                required
              />
            </>
          )}

          {error && (
            <div className="auth-error">
              {error}
            </div>
          )}

          <button
            className="auth-submit"
            type="submit"
            disabled={loading}
          >
            {loading
              ? "Please wait..."
              : mode === "login"
                ? "Login to Twiggy Genie"
                : "Create My Account"}
          </button>
        </form>

        <p className="auth-footer">
          Powered by Twiggy Genie AI
        </p>
      </div>
    </div>
  );
}

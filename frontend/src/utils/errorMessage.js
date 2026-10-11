import { ApiError } from "../api/client";

// Maps a caught error to copy a user should actually see. Never surfaces
// raw backend stack traces or internal detail.
export function toUserMessage(err, fallback = "Something went wrong. Please try again.") {
  if (!(err instanceof ApiError)) {
    return "Unable to reach the server. Check your connection and try again.";
  }
  switch (err.status) {
    case 400:
      return typeof err.detail === "string" ? err.detail : "That request wasn't valid.";
    case 401:
      // The backend's own 401 details are already written to be safe,
      // user-facing text (e.g. "Incorrect email or password") — showing a
      // blanket "please log in" here would be actively misleading on a
      // failed login attempt itself.
      return typeof err.detail === "string" ? err.detail : "Please log in to continue.";
    case 404:
      return typeof err.detail === "string" ? err.detail : "Not found.";
    case 422:
      return formatValidationDetail(err.detail) ?? "Some of the information provided wasn't valid.";
    case 500:
    case 502:
    case 503:
      return "The server had a problem handling that. Please try again shortly.";
    default:
      return typeof err.detail === "string" ? err.detail : fallback;
  }
}

function formatValidationDetail(detail) {
  if (Array.isArray(detail)) {
    return detail.map((item) => item.msg).join(" ");
  }
  return null;
}

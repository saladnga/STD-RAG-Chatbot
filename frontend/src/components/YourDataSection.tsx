import { useState } from "react";
import { EmailAuthProvider, reauthenticateWithCredential } from "firebase/auth";
import { apiFetch } from "../lib/api";
import { auth, authErrorMessage } from "../lib/firebase";
import { clearAuth } from "../lib/storage";
import { useNotify } from "../lib/notify";

// Download everything we store about the user, or delete the account for good.
export default function YourDataSection() {
  const notify = useNotify();
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);

  const download = async () => {
    setBusy(true);
    try {
      const res = await apiFetch("/auth/export");
      if (!res.ok) throw new Error();
      const url = URL.createObjectURL(await res.blob());
      const link = document.createElement("a");
      link.href = url;
      link.download = "troy-healthlink-data.json";
      link.click();
      URL.revokeObjectURL(url);
    } catch {
      notify.error("Could not download your data. Please try again.");
    } finally {
      setBusy(false);
    }
  };

  const deleteAccount = async () => {
    const user = auth.currentUser;
    if (!user?.email) return;
    setBusy(true);
    try {
      // The backend only deletes for a password entered in the last few minutes.
      await reauthenticateWithCredential(user, EmailAuthProvider.credential(user.email, password));
      await user.getIdToken(true); // a token that carries the new login time
      const res = await apiFetch("/auth/account", { method: "DELETE" });
      if (!res.ok) throw new Error((await res.json()).detail ?? "Could not delete your account.");
      clearAuth();
      window.location.href = "/";
    } catch (err) {
      notify.error(authErrorMessage(err));
      setBusy(false);
    }
  };

  const confirmDelete = () =>
    notify.confirm({
      title: "Delete your account?",
      content: "Your profile and every chat are deleted for good. This can't be undone.",
      okText: "Delete",
      danger: true,
      onOk: deleteAccount,
    });

  return (
    <div className="border-b border-troy-line pb-6">
      <h3 className="text-lg font-medium text-troy-ink mb-4 font-mono">Your data</h3>
      <div className="space-y-4">
        <button
          onClick={download}
          disabled={busy}
          className="btn-secondary"
        >
          Download my data
        </button>

        <div className="space-y-2">
          <label htmlFor="delete-password" className="field-label">
            To delete your account, enter your password
          </label>
          <div className="flex flex-wrap gap-2">
            <input
              id="delete-password"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="field flex-1 min-w-0 w-auto"
            />
            <button
              onClick={confirmDelete}
              disabled={busy || !password}
              className="btn-primary"
            >
              Delete account
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

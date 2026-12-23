import { useState } from "react";

import { api, type Role, type User, type UserIn } from "../api";
import { useLoad } from "../hooks";
import { ROLE_LABEL, useUser } from "../user";

const BLANK: UserIn = { username: "", email: "", name: "", role: "maker", active: true, customer_ids: [] };

/** Users, their role (maker, checker, admin) and the customers each can cost. */
export default function UsersPage() {
  const { user: me } = useUser();
  const users = useLoad(api.users, []);
  const customers = useLoad(api.customers, []);
  const [form, setForm] = useState<{ id: number | null; value: UserIn } | null>(null);
  const [error, setError] = useState<string | null>(null);

  const customerName = (id: number) => customers.data?.find((c) => c.id === id)?.name ?? `#${id}`;

  function toggleCustomer(id: number) {
    if (!form) return;
    const ids = form.value.customer_ids;
    setForm({ ...form, value: { ...form.value, customer_ids: ids.includes(id) ? ids.filter((x) => x !== id) : [...ids, id] } });
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!form) return;
    const value = { ...form.value, email: form.value.email?.trim() || null, password: form.value.password || undefined };
    try {
      if (form.id == null) await api.createUser(value);
      else await api.updateUser(form.id, value);
      setForm(null);
      setError(null);
      users.reload();
    } catch (err) {
      setError((err as Error).message);
    }
  }

  function edit(u: User) {
    const { id, has_password: _, ...value } = u;
    setForm({ id, value });
  }

  return (
    <>
      <div className="page-head">
        <div>
          <h1>Users &amp; access</h1>
          <div className="sub">
            Makers save and submit costings; checkers approve, reject and release them. Each user works only on the
            customers ticked here. Admins maintain master data and users, and see every customer.
          </div>
        </div>
        {!form && <button className="primary" onClick={() => setForm({ id: null, value: { ...BLANK } })}>Add user</button>}
      </div>

      {form && (
        <form className="card" onSubmit={save}>
          <h2>{form.id == null ? "New user" : `Edit ${form.value.username}`}</h2>
          {error && <div className="error">{error}</div>}
          <div className="form-grid">
            <label className="field">Username
              <input required value={form.value.username} pattern="[a-z0-9._\-]+" title="lower-case letters, digits, . _ -"
                     onChange={(e) => setForm({ ...form, value: { ...form.value, username: e.target.value } })} />
            </label>
            <label className="field">Name
              <input required value={form.value.name} onChange={(e) => setForm({ ...form, value: { ...form.value, name: e.target.value } })} />
            </label>
            <label className="field">Email (signs in with it)
              <input required type="email" value={form.value.email ?? ""}
                     onChange={(e) => setForm({ ...form, value: { ...form.value, email: e.target.value } })} />
            </label>
            <label className="field">{form.id == null ? "Password" : "New password (blank keeps the current one)"}
              <input type="password" autoComplete="new-password" minLength={8} required={form.id == null} value={form.value.password ?? ""}
                     title="At least 8 characters. A new password signs the user out everywhere."
                     onChange={(e) => setForm({ ...form, value: { ...form.value, password: e.target.value } })} />
            </label>
            <label className="field">Role
              <select value={form.value.role} onChange={(e) => setForm({ ...form, value: { ...form.value, role: e.target.value as Role } })}>
                {(Object.keys(ROLE_LABEL) as Role[]).map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}
              </select>
            </label>
            <label className="check" style={{ alignSelf: "end" }}>
              <input type="checkbox" checked={form.value.active}
                     onChange={(e) => setForm({ ...form, value: { ...form.value, active: e.target.checked } })} />
              Active
            </label>
          </div>
          {form.value.role !== "admin" && (
            <fieldset className="checks" style={{ marginTop: 12 }}>
              <legend>Customers</legend>
              {customers.data?.map((c) => (
                <label key={c.id} className="check">
                  <input type="checkbox" checked={form.value.customer_ids.includes(c.id)} onChange={() => toggleCustomer(c.id)} />
                  {c.name}
                </label>
              ))}
            </fieldset>
          )}
          <div className="row" style={{ marginTop: 14 }}>
            <button className="primary" type="submit">Save</button>
            <button type="button" onClick={() => { setForm(null); setError(null); }}>Cancel</button>
          </div>
        </form>
      )}

      <div className="card flush">
        {users.error && <div className="error">{users.error}</div>}
        <table>
          <thead><tr><th>Username</th><th>Email</th><th>Name</th><th>Role</th><th>Customers</th><th>Status</th><th /></tr></thead>
          <tbody>
            {users.data?.map((u) => (
              <tr key={u.id}>
                <td><strong>{u.username}</strong>{u.id === me.id && <span className="muted small"> (you)</span>}</td>
                <td>{u.email ?? <span className="muted">None</span>}</td>
                <td>{u.name}</td>
                <td><span className={`badge role-${u.role}`}>{ROLE_LABEL[u.role]}</span></td>
                <td>{u.role === "admin" ? <span className="muted">All</span> : u.customer_ids.map(customerName).join(", ") || <span className="muted">None</span>}</td>
                <td>{u.active ? (u.has_password ? "Active" : "No password yet") : <span className="muted">Inactive</span>}</td>
                <td><button className="link" onClick={() => edit(u)}>Edit</button></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  );
}

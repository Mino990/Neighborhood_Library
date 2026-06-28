"use client";

import { useEffect, useState } from "react";
import { api } from "../lib/api";

export default function Home() {
  const [tab, setTab] = useState("books");
  const [books, setBooks] = useState([]);
  const [members, setMembers] = useState([]);
  const [loans, setLoans] = useState([]);
  const [error, setError] = useState("");

  async function refresh() {
    const [b, m, l] = await Promise.all([
      api("/books"), api("/members"), api("/loans?active=true"),
    ]);
    setBooks(b); setMembers(m); setLoans(l);
  }

  // Fetch on load, then poll so changes made directly in the DB show up too.
  // Polling is silent: it updates data but must NOT clear an error the user is
  // currently reading (e.g. "cannot delete a borrowed book").
  useEffect(() => {
    const tick = () => refresh().catch(() => {});
    tick();
    const id = setInterval(tick, 5000);
    return () => clearInterval(id);
  }, []);

  async function act(fn) {
    try { await fn(); await refresh(); setError(""); }
    catch (e) { setError(e.message); }
  }

  return (
    <div className="container">
      <div className="header">
        <div>
          <h1>Neighborhood Library</h1>
          <p className="subtitle">Manage members, books, and lending</p>
        </div>
        <button className="ghost" onClick={() => act(refresh)}>↻ Refresh</button>
      </div>
      <div className="tabs">
        {["books", "members", "loans"].map((t) => (
          <button key={t} className={`tab ${tab === t ? "active" : ""}`} onClick={() => setTab(t)}>
            {t[0].toUpperCase() + t.slice(1)}
          </button>
        ))}
      </div>
      {error && <div className="error">{error}</div>}
      {tab === "books" && <BooksTab books={books} members={members} act={act} refresh={refresh} />}
      {tab === "members" && <MembersTab members={members} act={act} refresh={refresh} />}
      {tab === "loans" && <LoansTab loans={loans} act={act} refresh={refresh} />}
    </div>
  );
}

function CardHead({ title, act, refresh }) {
  return (
    <div className="card-head">
      <h2>{title}</h2>
      <button className="ghost" onClick={() => act(refresh)}>↻ Refresh</button>
    </div>
  );
}

function BooksTab({ books, members, act, refresh }) {
  const [form, setForm] = useState({ title: "", author: "", isbn: "", total_copies: 1 });
  const [borrow, setBorrow] = useState({ member_id: "", book_id: "" });
  const [edit, setEdit] = useState(null);  // {id, title, author, isbn} while editing
  return (
    <>
      <div className="card">
        <h2>Add a book</h2>
        <div className="row">
          <div className="field"><label>Title</label>
            <input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} /></div>
          <div className="field"><label>Author</label>
            <input value={form.author} onChange={(e) => setForm({ ...form, author: e.target.value })} /></div>
          <div className="field"><label>ISBN <span className="muted">(optional)</span></label>
            <input value={form.isbn} onChange={(e) => setForm({ ...form, isbn: e.target.value })} /></div>
          <div className="field" style={{ maxWidth: 110 }}><label>Copies</label>
            <input type="number" min="1" value={form.total_copies}
              onChange={(e) => setForm({ ...form, total_copies: Number(e.target.value) })} /></div>
          <button className="primary" onClick={() => act(async () => {
            await api("/books", { method: "POST", body: JSON.stringify({ ...form, isbn: form.isbn || null }) });
            setForm({ title: "", author: "", isbn: "", total_copies: 1 });
          })}>Add</button>
        </div>
      </div>
      <div className="card">
        <h2>Borrow a book</h2>
        <div className="row">
          <div className="field"><label>Member</label>
            <select value={borrow.member_id} onChange={(e) => setBorrow({ ...borrow, member_id: e.target.value })}>
              <option value="">Select member...</option>
              {members.map((m) => <option key={m.id} value={m.id}>{m.name}</option>)}
            </select></div>
          <div className="field"><label>Book</label>
            <select value={borrow.book_id} onChange={(e) => setBorrow({ ...borrow, book_id: e.target.value })}>
              <option value="">Select book...</option>
              {books.filter((b) => b.available_copies > 0).map((b) => <option key={b.id} value={b.id}>{b.title}</option>)}
            </select></div>
          <button className="primary" disabled={!borrow.member_id || !borrow.book_id}
            onClick={() => act(async () => {
              await api("/loans", { method: "POST", body: JSON.stringify({
                member_id: Number(borrow.member_id), book_id: Number(borrow.book_id) }) });
              setBorrow({ member_id: "", book_id: "" });
            })}>Borrow</button>
        </div>
      </div>
      <div className="card">
        <CardHead title="Catalogue" act={act} refresh={refresh} />
        {books.length === 0 ? <p className="empty">No books yet.</p> : (
          <table><thead><tr><th>Title</th><th>Author</th><th>ISBN</th><th>Availability</th><th></th></tr></thead>
            <tbody>{books.map((b) => edit && edit.id === b.id ? (
              <tr key={b.id}>
                <td><input value={edit.title} onChange={(e) => setEdit({ ...edit, title: e.target.value })} /></td>
                <td><input value={edit.author} onChange={(e) => setEdit({ ...edit, author: e.target.value })} /></td>
                <td><input value={edit.isbn} placeholder="ISBN" onChange={(e) => setEdit({ ...edit, isbn: e.target.value })} /></td>
                <td>{b.available_copies}/{b.total_copies}</td>
                <td className="right nowrap">
                  <button className="primary" onClick={() => act(async () => {
                    await api(`/books/${b.id}`, { method: "PUT", body: JSON.stringify({
                      title: edit.title, author: edit.author, isbn: edit.isbn || null }) });
                    setEdit(null);
                  })}>Save</button>{" "}
                  <button className="ghost" onClick={() => setEdit(null)}>Cancel</button>
                </td>
              </tr>
            ) : (
              <tr key={b.id}><td>{b.title}</td><td>{b.author}</td><td>{b.isbn || "—"}</td>
                <td>{b.available_copies > 0
                  ? <span className="badge ok">{b.available_copies}/{b.total_copies} available</span>
                  : <span className="badge out">All out</span>}</td>
                <td className="right nowrap">
                  <button className="ghost" onClick={() =>
                    setEdit({ id: b.id, title: b.title, author: b.author, isbn: b.isbn || "" })}>Edit</button>{" "}
                  <button className="ghost danger" onClick={() => {
                    if (confirm(`Delete "${b.title}"?`))
                      act(() => api(`/books/${b.id}`, { method: "DELETE" }));
                  }}>Delete</button></td></tr>
            ))}</tbody></table>
        )}
      </div>
    </>
  );
}

function MembersTab({ members, act, refresh }) {
  const [form, setForm] = useState({ name: "", email: "", phone: "" });
  const [edit, setEdit] = useState(null);  // {id, name, email, phone} while editing
  return (
    <>
      <div className="card">
        <h2>Add a member</h2>
        <div className="row">
          <div className="field"><label>Name</label>
            <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
          <div className="field"><label>Email</label>
            <input value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
          <div className="field"><label>Phone</label>
            <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} /></div>
          <button className="primary" onClick={() => act(async () => {
            await api("/members", { method: "POST", body: JSON.stringify(form) });
            setForm({ name: "", email: "", phone: "" });
          })}>Add</button>
        </div>
      </div>
      <div className="card">
        <CardHead title="Members" act={act} refresh={refresh} />
        {members.length === 0 ? <p className="empty">No members yet.</p> : (
          <table><thead><tr><th>Name</th><th>Email</th><th>Phone</th><th></th></tr></thead>
            <tbody>{members.map((m) => edit && edit.id === m.id ? (
              <tr key={m.id}>
                <td><input value={edit.name} onChange={(e) => setEdit({ ...edit, name: e.target.value })} /></td>
                <td><input value={edit.email} onChange={(e) => setEdit({ ...edit, email: e.target.value })} /></td>
                <td><input value={edit.phone} placeholder="Phone" onChange={(e) => setEdit({ ...edit, phone: e.target.value })} /></td>
                <td className="right nowrap">
                  <button className="primary" onClick={() => act(async () => {
                    await api(`/members/${m.id}`, { method: "PUT", body: JSON.stringify({
                      name: edit.name, email: edit.email, phone: edit.phone || null }) });
                    setEdit(null);
                  })}>Save</button>{" "}
                  <button className="ghost" onClick={() => setEdit(null)}>Cancel</button>
                </td>
              </tr>
            ) : (
              <tr key={m.id}><td>{m.name}</td><td>{m.email}</td><td>{m.phone || "-"}</td>
                <td className="right nowrap">
                  <button className="ghost" onClick={() =>
                    setEdit({ id: m.id, name: m.name, email: m.email, phone: m.phone || "" })}>Edit</button>{" "}
                  <button className="ghost danger" onClick={() => {
                    if (confirm(`Delete member "${m.name}"?`))
                      act(() => api(`/members/${m.id}`, { method: "DELETE" }));
                  }}>Delete</button></td></tr>
            ))}</tbody></table>
        )}
      </div>
    </>
  );
}

function LoansTab({ loans, act, refresh }) {
  return (
    <div className="card">
      <CardHead title="Currently borrowed" act={act} refresh={refresh} />
      {loans.length === 0 ? <p className="empty">Nothing is checked out right now.</p> : (
        <table><thead><tr><th>Book</th><th>Member</th><th>Due</th><th></th></tr></thead>
          <tbody>{loans.map((l) => (
            <tr key={l.id}><td>{l.book_title}</td><td>{l.member_name}</td>
              <td>{new Date(l.due_date).toLocaleDateString()}{" "}
                {l.is_overdue && <span className="badge overdue">Overdue</span>}</td>
              <td className="right nowrap">
                <button className="ghost" onClick={() => {
                  const v = prompt("Extend due date by how many days?", "7");
                  if (v === null) return;
                  const days = Number(v);
                  if (!Number.isInteger(days) || days < 1) { alert("Enter a positive whole number of days."); return; }
                  act(() => api(`/loans/${l.id}/extend`, { method: "POST", body: JSON.stringify({ extra_days: days }) }));
                }}>Extend</button>{" "}
                <button className="ghost" onClick={() => act(() =>
                  api(`/loans/${l.id}/return`, { method: "POST" }))}>Return</button></td></tr>
          ))}</tbody></table>
      )}
    </div>
  );
}

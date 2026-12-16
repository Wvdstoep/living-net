"""patch_life7b_dfeel.py (7B.6, 2026-12-13): the action-conditioned feel forecast.
  net5: out_dfeel (state + a command -> how D,S,A will CHANGE at +1 and +4 moments, tanh); trained at night from the diary (the command
        decided at i is the 'own' of moment i+1); read beside the feel head in feel_report (dmae1/dper1, dmae4/dper4: error vs 'no change');
        feel_plan turns on at a night where the forecast beats 'no change' at both horizons (and off again when it does not); saved with the self.
  think.plan: with feel_plan on, a candidate's worth also counts the feel it forecasts for that command: less need (D) is good, a little
        contact (S) too (feel_plan_w); the per-candidate gain goes to the record as feelGain.
Idempotent; backups in /app/local/checks/life7b/pre_dfeel/. Run: python3 lab/patch_life7b_dfeel.py"""
import os, shutil
NET = '/app/workspace/living-net7b'; BK = '/app/local/checks/life7b/pre_dfeel'; os.makedirs(BK, exist_ok=True)

def patch(rel, edits, mark):
    p = os.path.join(NET, rel); s = open(p).read()
    if mark in s: print(rel, 'already patched'); return
    shutil.copy2(p, os.path.join(BK, os.path.basename(rel)))
    for old, new in edits:
        assert s.count(old) == 1, (rel, old[:70], s.count(old)); s = s.replace(old, new)
    open(p, 'w').write(s); print(rel, 'patched', len(edits), 'edits')

patch('livingnet/net5.py', [
    ("        self.out_voice = nn.Linear(H, 4); self.voice_w = 0.3",
     "        self.out_dfeel = nn.Sequential(nn.Linear(H + OWN, 64), nn.Tanh(), nn.Linear(64, 6)); self.dfeel_w, self.feel_plan, self.feel_plan_w = 0.5, False, 0.5   # (7B.6) how D,S,A will CHANGE at +1 and +4 given a command; the planner uses it once it beats 'no change'\n"
     "        self.out_voice = nn.Linear(H, 4); self.voice_w = 0.3"),
    # the loss
    ("                    lf_ = self.feel_w * F.smooth_l1_loss(torch.sigmoid(self.out_feel(hf)), ftg); total = total + lf_; self._part('feel', lf_)\n",
     "                    lf_ = self.feel_w * F.smooth_l1_loss(torch.sigmoid(self.out_feel(hf)), ftg); total = total + lf_; self._part('feel', lf_)\n"
     "                rows = [(b, r) for b, r in ((b, self._dfeel_target(min(N - 1, starts[b] + t))) for b in range(B)) if r is not None]   # (7B.6) the change of D,S,A at +1 and +4, given the command it gave\n"
     "                if rows:\n"
     "                    hb = h[[b for b, _ in rows]]; hb = hb.detach() if self.feel_detach else hb\n"
     "                    ow = torch.tensor(np.stack([r[1] for _, r in rows])); tg = torch.tensor(np.stack([r[0] for _, r in rows]))\n"
     "                    ld_ = self.dfeel_w * F.smooth_l1_loss(torch.tanh(self.out_dfeel(torch.cat([hb, ow], 1))), tg); total = total + ld_; self._part('dfeel', ld_)\n"),
    ("    def feel_report(self, day, n=400):",
     "    def _dfeel_target(self, i):\n"
     "        \"\"\"(7B.6) for diary moment i: (the change of D,S,A at i+1 and i+4 as one vector of 6, the command decided at i = own of i+1), or None\"\"\"\n"
     "        d = self.diary; fl = d.get('feel', []); ol = d.get('own', []); dd = d['day']; N = len(dd)\n"
     "        if i + 4 >= N or i + 4 >= len(fl) or i + 1 >= len(ol) or ol[i + 1] is None or dd[i + 4] != dd[i] or any(fl[j] is None for j in (i, i + 1, i + 4)): return None\n"
     "        f0 = np.asarray(list(fl[i])[:3], np.float32); f1 = np.asarray(list(fl[i + 1])[:3], np.float32); f4 = np.asarray(list(fl[i + 4])[:3], np.float32)\n"
     "        return np.concatenate([f1 - f0, f4 - f0]).astype(np.float32), np.asarray(ol[i + 1], np.float32).flatten()[:OWN]\n\n"
     "    def feel_report(self, day, n=400):"),
    ("        h = torch.zeros(1, self.H); err = per = 0.0; k = 0\n",
     "        h = torch.zeros(1, self.H); err = per = 0.0; k = 0; de = np.zeros(2); dp = np.zeros(2); kd = 0   # (7B.6) the change forecast vs 'no change', at +1 and +4\n"),
    ("                err += float((p - nx).abs().mean()); per += float((now - nx).abs().mean()); k += 1\n",
     "                err += float((p - nx).abs().mean()); per += float((now - nx).abs().mean()); k += 1\n"
     "                tgo = self._dfeel_target(i)\n"
     "                if tgo is not None:\n"
     "                    q = torch.tanh(self.out_dfeel(torch.cat([h, torch.tensor(tgo[1])[None]], 1)))[0].numpy(); de += [np.abs(q[:3] - tgo[0][:3]).mean(), np.abs(q[3:] - tgo[0][3:]).mean()]; dp += [np.abs(tgo[0][:3]).mean(), np.abs(tgo[0][3:]).mean()]; kd += 1\n"),
    ("        return {'mae': round(err / k, 4), 'persist': round(per / k, 4), 'n': k, 'detached': bool(self.feel_detach)} if k else None",
     "        return {'mae': round(err / k, 4), 'persist': round(per / k, 4), 'n': k, 'detached': bool(self.feel_detach),\n"
     "                **({'dmae1': round(float(de[0] / kd), 4), 'dper1': round(float(dp[0] / kd), 4), 'dmae4': round(float(de[1] / kd), 4), 'dper4': round(float(dp[1] / kd), 4), 'dn': kd} if kd else {})} if k else None"),
    ("        if self.feel_on: st['night']['feel'] = self.feel_report(m.day)",
     "        if self.feel_on:\n"
     "            st['night']['feel'] = fr_ = self.feel_report(m.day)\n"
     "            if fr_ and fr_.get('dn', 0) >= 10: self.feel_plan = bool(fr_['dmae1'] < fr_['dper1'] and fr_['dmae4'] < fr_['dper4'])   # (7B.6) the planner weighs the feel forecast only while it beats 'no change'\n"
     "            st['night']['feelPlan'] = bool(self.feel_plan)"),
    # save / load
    ("'feel': {'state': self.body.feel(), 'detach': self.feel_detach, 'w': self.feel_w, 'lenient_w': self.lenient_w} if getattr(self, 'body', None) is not None else None,",
     "'feel': {'state': self.body.feel(), 'detach': self.feel_detach, 'w': self.feel_w, 'lenient_w': self.lenient_w, 'plan': bool(self.feel_plan), 'dw': self.dfeel_w} if getattr(self, 'body', None) is not None else None,"),
    ("        for head in ('out_voice.', 'out_feel.'):", "        for head in ('out_voice.', 'out_feel.', 'out_dfeel.'):"),
    ("net.feel_w = s['feel'].get('w', 0.5); net.lenient_w = s['feel'].get('lenient_w', 0.15)",
     "net.feel_w = s['feel'].get('w', 0.5); net.lenient_w = s['feel'].get('lenient_w', 0.15); net.feel_plan = bool(s['feel'].get('plan', False)); net.dfeel_w = s['feel'].get('dw', 0.5)   # (7B.6)"),
], '(7B.6)')

patch('livingnet/think.py', [
    ("        h2 = imagine(net, h1, own2); v1, v2 = torch.sigmoid(net.out_value(h1))[:, 0], torch.sigmoid(net.out_value(h2))[:, 0]\n        return torch.maximum(v1, 0.9 * v2), h1",
     "        h2 = imagine(net, h1, own2); v1, v2 = torch.sigmoid(net.out_value(h1))[:, 0], torch.sigmoid(net.out_value(h2))[:, 0]; v = torch.maximum(v1, 0.9 * v2)\n"
     "        if getattr(net, 'feel_plan', False) and getattr(net, 'out_dfeel', None) is not None:   # (7B.6) what each command would do to its need and contact, as it forecasts it\n"
     "            df = torch.tanh(net.out_dfeel(torch.cat([hb, torch.as_tensor(np.asarray(own, np.float32)).view(B, -1)], 1)))\n"
     "            gain = -(df[:, 0] + 0.5 * df[:, 3]) + 0.5 * (df[:, 1] + 0.5 * df[:, 4]); v = v + net.feel_plan_w * gain; out['feelGain'] = [round(float(x), 3) for x in gain]\n"
     "        return v, h1"),
], '(7B.6)')
print('done')

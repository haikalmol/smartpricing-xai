import json, numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family': 'Charis SIL', 'font.size': 8})
DS = [('German', 'german'), ('Taiwan (in scope)', 'taiwan_scope'), ('HELOC', 'heloc')]
J = lambda f: json.load(open('./' + f))
pairs = [('max_all', 'Max vs all-avg'), ('cut_all', 'Cutoff vs all-avg'), ('max_cut', 'Max vs cutoff'), ('clip_cut', 'Clipped vs cutoff')]
fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.7), sharey=True)
for ax, (lab, n) in zip(axes, DS):
    d = J(f'v3_{n}_main.json')['stmt']; x = np.arange(len(pairs)); w = 0.38
    for off, met, col, nm in [(-w/2, 'top1', '#2C6E91', 'Same first statement'), (w/2, 'set', '#E39B3A', 'Same statement set')]:
        v = np.array([d[f'{met}_{p}'] for p, _ in pairs])
        ax.bar(x + off, v[:, 0], w, color=col, label=nm, yerr=[v[:, 0] - v[:, 1], v[:, 2] - v[:, 0]], capsize=2, error_kw={'lw': 0.7})
    ax.set_xticks(x); ax.set_xticklabels([l for _, l in pairs], rotation=35, ha='right', fontsize=7); ax.set_title(lab, fontsize=8.5)
    ax.set_ylim(0, 105); ax.spines[['top', 'right']].set_visible(False)
axes[0].set_ylabel('% of declined applicants'); axes[0].legend(frameon=False, fontsize=6.5, loc='upper left')
plt.tight_layout(); plt.savefig('./fig_r1_agreement.png', dpi=300)
refs = [('max', 'Max'), ('all', 'All-avg'), ('cut', 'Cutoff'), ('clip', 'Clipped')]
fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.5), sharey=True)
rng = np.random.default_rng(1)
for ax, (lab, n) in zip(axes, DS):
    raw = J(f'v3_boot_{n}.json')['raw']['full']
    data = [100 * np.array(raw[f'{r}_stmt']) for r, _ in refs]
    ax.boxplot(data, widths=0.5, showfliers=False, medianprops={'color': 'k'})
    for i, v in enumerate(data):
        ax.scatter(i + 1 + rng.uniform(-0.18, 0.18, len(v)), v, s=4, alpha=0.45, color='#2C6E91')
    ax.set_xticks(range(1, 5)); ax.set_xticklabels([l for _, l in refs], fontsize=7); ax.set_title(lab, fontsize=8.5)
    ax.set_ylim(0, 102); ax.spines[['top', 'right']].set_visible(False)
axes[0].set_ylabel('% same first statement\nas original scorecard')
plt.tight_layout(); plt.savefig('./fig_r1_boot.png', dpi=300); print('ok')

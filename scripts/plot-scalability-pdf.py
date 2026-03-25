import pandas as pd
import env
import matplotlib as mpl
import matplotlib.pyplot as plt
import os

try:
    import seaborn as sns
    sns.set_theme(style='darkgrid')
except Exception:
    if 'seaborn-darkgrid' in plt.style.available:
        plt.style.use('seaborn-darkgrid')
    else:
        plt.style.use('ggplot')

sb = pd.read_csv(os.path.join(env.OUTPUT_DIR, 'SB-RMW.csv'), index_col=0)

mpl.rc('xtick', labelsize=20)
mpl.rc('ytick', labelsize=20)
mpl.rc('axes', titlesize=20)
mpl.rc('legend', fontsize=20)

fig, ax = plt.subplots(figsize=(12, 6))

cols = list(sb.columns)

styles_map = ['--s', '-o', ':d']
colors_map = ['#c73e1d', '#004c6d', '#2d9f2d']
styles = styles_map[:len(cols)]
colors = colors_map[:len(cols)]

sb[cols].plot(
    ax=ax,
    style=styles,
    color=colors,
    logy=True,
    linewidth=2,
    markersize=7
)

# ensure the plot box (spines) is visible
for spine_name in ('left', 'right', 'top', 'bottom'):
    spine = ax.spines[spine_name]
    spine.set_visible(True)
    spine.set_linewidth(1.0)
    spine.set_color('#222222')

ax.set_frame_on(True)
ax.xaxis.set_ticks_position('bottom')
ax.yaxis.set_ticks_position('left')
ax.tick_params(which='both', direction='in', length=6)

ax.set_facecolor('#fbfbfb')
ax.grid(True, which='both', linestyle='--', linewidth=0.5, alpha=0.7)

ax.set_xlabel('Number of threads, N', fontsize=20)
ax.set_ylabel('Verification time (ms)', fontsize=20)
ax.legend(loc='upper right', bbox_to_anchor=(1, 1))

plt.savefig(os.path.join(env.OUTPUT_DIR, 'sb-benchmarks.pdf'), bbox_inches='tight')
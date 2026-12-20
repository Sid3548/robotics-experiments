"""Export a scientific figure; no fitted scaling-law claim."""
import json
import numpy as np

def plot_scaling(root,metrics,specs,statuses,objectmeans,indices):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import ScalarFormatter
    met={m['arm']:m for m in metrics}
    fig,axes=plt.subplots(1,2,figsize=(12.5,5.5),layout='constrained')
    colours={'SmolLM2':'#c65a13','Qwen2.5':'#2366a8','Tiny probes':'#59636d','Material classifier':'#278550'}
    for family in colours:
        selected=[s for s in specs if s['arm'] in met and s.get('params_m') is not None and
                  (s.get('kind')=='material' if family=='Material classifier' else
                   (not s.get('kind') and not s['arm'].startswith(('SmolLM2','Qwen2.5')) if family=='Tiny probes' else s['arm'].startswith(family)))]
        selected.sort(key=lambda s:statuses[s['arm']].get('parameter_count') or s['params_m']*1e6)
        xs=[(statuses[s['arm']].get('parameter_count') or s['params_m']*1e6)/1e6 for s in selected]
        ys=[met[s['arm']]['clean_pct'] for s in selected]
        lows=[];highs=[]
        for s,y in zip(selected,ys):
            lo,hi=np.percentile(100*objectmeans[s['arm']][indices].mean(axis=1),[2.5,97.5]);lows.append(max(0,y-lo));highs.append(max(0,hi-y))
        legend_label=family+' (all fallback)' if family=='Tiny probes' and all(met[s['arm']]['native_valid_objects']==0 for s in selected) else family
        axes[0].errorbar(xs,ys,yerr=[lows,highs],fmt='o' if family in ('Tiny probes','Material classifier') else 'o-',color=colours[family],label=legend_label,capsize=3,lw=1.4)
        if family!='Material classifier':axes[1].plot(xs,[met[s['arm']]['parse_fail_pct'] for s in selected],'o' if family=='Tiny probes' else 'o-',color=colours[family],label=family,lw=1.4)
        for x,y,s in zip(xs,ys,selected):
            label=('Material 22M' if family=='Material classifier' else s['arm']).replace('-Instruct','').replace('SmolLM2-','').replace('Qwen2.5-','').replace('AhiskaAI-','Ahiska ')
            offset=(4,8) if 'Stentor' not in s['arm'] else (4,-17)
            if family=='Material classifier':offset=(-8,34)
            axes[0].annotate(label,(x,y),xytext=offset,textcoords='offset points',fontsize=8,ha='right' if family=='Material classifier' else 'left')
    for name,color,style in [('vision-only-fixed','#777777',':'),('vision-only-size','#3f8655','--'),('oracle','#333333','-.')]:
        axes[0].axhline(met[name]['clean_pct'],color=color,ls=style,lw=1.2,label=f"{name}: {met[name]['clean_pct']:.1f}%")
    if 'GPT-6.1-Sol-multipliers' in met:
        value=met['GPT-6.1-Sol-multipliers']['clean_pct'];axes[0].axhline(value,color='#7b4a97',ls='--',lw=1.3,label=f'Audited cached GPT (size undisclosed): {value:.1f}%')
    for ax in axes:
        ax.set_xscale('log');ax.set_xlim(7,3300);ax.set_ylim(-4,106)
        ax.set_xticks([10,30,100,300,1000,3000]);ax.xaxis.set_major_formatter(ScalarFormatter())
        ax.set_xlabel('Actual parameter count (millions; log axis)');ax.grid(axis='y',alpha=.22)
        ax.spines[['top','right']].set_visible(False)
    axes[0].set_ylabel('Success without damage (%)');axes[1].set_ylabel('Invalid JSON / schema (%)')
    axes[0].set_title('Paired MuJoCo trials; object-bootstrap 95% intervals',fontsize=11)
    axes[1].set_title('Protocol reliability; failures use size-only fallback',fontsize=11)
    axes[0].legend(loc='lower left',fontsize=8,framealpha=.9)
    note=('3B absent from completed runs. ' if not any(s.get('mlx_4bit') and s['arm'] in met for s in specs) else '')+('GPT size undisclosed: horizontal reference only. ' if 'GPT-6.1-Sol-multipliers' in met else '')+'Lines connect checkpoints; no scaling fit. Families/training/language/precision differ. Classifier has no JSON-generation stage.'
    fig.text(.5,-.02,note,ha='center',va='top',fontsize=8)
    fig.suptitle('Reasoning-layer size vs simulated grip-force performance',fontsize=15)
    fig.savefig(root/'scaling.png',dpi=180,bbox_inches='tight');fig.savefig(root/'scaling.svg',bbox_inches='tight');plt.close(fig)

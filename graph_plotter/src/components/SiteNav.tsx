import React from 'react';
import { ArrowLeft, Menu } from 'lucide-react';

/**
 * Back + menu buttons that hand control to the DCRM website hosting this plotter
 * (templates/graph_plotter.html). Only shown when the plotter runs inside that page's iframe.
 */
const isEmbedded = (() => {
    try {
        return window.self !== window.top;
    } catch {
        return true; // cross-origin access to window.top throws, which also means we're framed
    }
})();

const tellSite = (action: 'back' | 'menu') => {
    // Nothing sensitive is sent; the host page checks the origin before acting.
    window.parent.postMessage({ source: 'dcrm-plotter', action }, '*');
};

export const SiteNav: React.FC = () => {
    if (!isEmbedded) return null;

    const btn = 'w-8 h-8 flex items-center justify-center rounded-lg text-slate-500 hover:text-slate-800 hover:bg-slate-100 border border-slate-200 transition-colors';

    return (
        <div className="flex items-center gap-1.5 mr-3 pr-3 border-r border-slate-200">
            <button onClick={() => tellSite('back')} className={btn} title="Back to DCRM System" aria-label="Back to DCRM System">
                <ArrowLeft size={16} />
            </button>
            <button onClick={() => tellSite('menu')} className={btn} title="Site menu" aria-label="Open site menu">
                <Menu size={16} />
            </button>
        </div>
    );
};

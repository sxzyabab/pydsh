'右侧侧栏的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,秒,视口宽

__all__=['样式模块','所有样式']

样式模块='sidebar-right'
前缀=f'[data-dsh-css="{样式模块}"]'

样式文本=f'''
/*
 * The Sidebar's own chrome only: the panel box, its two strip-end controls, and
 * the placeholder tab bodies. Everything inside the split tree is styled by the
 * docking kit; the expand button in the conversation header has its own sheet.
 * Tokens only.
 */

/*
 * One content tree uses the frame's width normally and fills the viewport in
 * fullscreen. The frame retains a shown wide panel's track in both modes.
 *
 * Hidden, docked Grid items translate off the frame's right edge rather than
 * unmounted, so showing and hiding are one slide in both presentations. The
 * transform rides the same variables as the frame's track transition (ui-theme
 * base.css); while squeezing, the panel's left edge and the conversation's right
 * edge therefore travel together. Visibility flips after the slide so the box
 * is out of reach once off-edge, and flips back before the slide starts.
 *
 * The normal panel is below frame overlays (20); fullscreen (40) covers the
 * frame and remains below independently floating panels (60). The common
 * content root owns no stacking context or transform.
 */
{前缀}.session{{ {样式({
    '显示':'contents',
})} }}

{前缀}.session[hidden]{{ {样式({
    '显示':'none',
})} }}

{前缀}.panel{{ {样式({
    变量('dsh-dockkit-dock-layer'):10,
    变量('dsh-dockkit-float-layer'):60,
    '定位':'absolute',
    '上':0,
    '右':0,
    '下':0,
    '显示':'flex',
    '弹性方向':'column',
    '最小宽度':0,
    '指针事件':'none',
})} }}

/* Only docked Grid items slide. Their common ancestor remains untransformed,
   unclipped and without a stacking context, so fixed floating children escape. */
{前缀}.panel :global([data-dockkit-host='dock']),{前缀}.panel :global([data-dockkit-empty]),{前缀}.panel :global([data-dockkit-divider]){{ {样式({
    '变换':'translateX(var(--dsh-sidebar-width))',
    '可见性':'hidden',
    '过渡':f'transform var(--ds-transition-duration-slow) var(--ds-ease-in-out), visibility 0{秒} linear var(--ds-transition-duration-slow)',
})} }}

{前缀}.panel[data-sidebar-right-open] :global([data-dockkit-host='dock']),{前缀}.panel[data-sidebar-right-open] :global([data-dockkit-empty]),{前缀}.panel[data-sidebar-right-open] :global([data-dockkit-divider]){{ {样式({
    '变换':'none',
    '可见性':'visible',
    '过渡':'transform var(--ds-transition-duration-slow) var(--ds-ease-in-out)',
})} }}

{前缀}.panel[data-sidebar-right-panel='fullscreen']{{ {样式({
    变量('dsh-dockkit-dock-layer'):40,
})} }}

/* No whole-box subtraction here: Electron drag regions are window geometry,
   not stacking, so a strip row inside this fullscreen content that marks itself
   `data-window-drag` (ui-dockkit) still owns the drag over its own box, and
   ui-web base.css subtracts interactive elements and portalled overlays. A
   panel-wide no-drag would trade that drag affordance away. */

/* Windows keeps caption controls above fullscreen file and terminal panels. */
:global([data-windows-titlebar]) {前缀}.panel[data-sidebar-right-panel='fullscreen']{{ {样式({
    '最大宽度':f'calc(100{视口宽} - var(--dsh-frame-sidebar-col, 0px))',
})} }}

:global([data-windows-titlebar]) {前缀}.panel[data-sidebar-right-panel='fullscreen'] :global([data-dockkit-column='0'][data-dockkit-pane]){{ {样式({
    '边框圆角':'var(--dsh-windows-content-radius) 0 0 0',
    '角形状':'round',
})} }}

/* macOS fullscreen: the panel reaches the window's top-left corner, where the
   hiddenInset traffic lights (x 16..~68) float over the first pane's tab
   strip. Widen that strip's start inset (dockkit publishes the variable);
   the second Grid column sits clear of the lights and uses the ordinary inset. */
/* Lights end near x 68; 88 leaves the same 20px of air the conversation
     header's leading controls keep after them (ui-sidebar HeaderLeadingControls). */
:global([data-platform='darwin']) {前缀}.panel[data-sidebar-right-panel='fullscreen'] :global([data-dockkit-host='dock'][data-dockkit-column='0']){{ {样式({
    变量('dsh-dockkit-strip-inline-start'):f'88{像素}',
})} }}

:global([data-platform='darwin']) {前缀}.panel[data-sidebar-right-panel='fullscreen'] :global([data-dockkit-host='dock'][data-dockkit-column='1']){{ {样式({
    变量('dsh-dockkit-strip-inline-start'):f'10{像素}',
})} }}

/* Window fullscreen hides the traffic lights (html[data-fullscreen], desktop
   preload); the first pane's strip keeps only the ordinary inset. */
:global([data-platform='darwin'][data-fullscreen]) {前缀}.panel[data-sidebar-right-panel='fullscreen'] :global([data-dockkit-host='dock'][data-dockkit-column='0']){{ {样式({
    变量('dsh-dockkit-strip-inline-start'):f'10{像素}',
})} }}

@media (prefers-reduced-motion: reduce){{
    {前缀}.panel :global([data-dockkit-host='dock']),{前缀}.panel :global([data-dockkit-empty]),{前缀}.panel :global([data-dockkit-divider]){{ {样式({
        '过渡':'none',
    })} }}
}}

/* The geometry of a message's action row button (ui-chat MessageIconActions),
   shared with the kit's split control beside it: a 28px circle around a 15px glyph. */
{前缀}.iconButton{{ {样式({
    '显示':'inline-flex',
    '弹性':'none',
    '交叉轴对齐':'center',
    '主轴对齐':'center',
    '宽度':f'28{像素}',
    '高度':f'28{像素}',
    '内边距':f'6{像素}',
    '颜色':变量('dsw-alias-label-secondary'),
    '行高':1,
    '背景':'transparent',
    '边框':'none',
    '边框圆角':变量('dsw-radius-sm'),
    '光标':'pointer',
})} }}

{前缀}.iconButton svg{{ {样式({
    '宽度':f'15{像素}',
    '高度':f'15{像素}',
})} }}

{前缀}.iconButton:hover{{ {样式({
    '背景':变量('dsw-alias-interactive-bg-hover'),
})} }}

/* The expand button's glyph, so collapse and expand share one affordance. */
{前缀}.collapseGlyph{{ {样式({
    '变换':'scaleX(-1)',
})} }}

{前缀}.panelBody{{ {样式({
    '显示':'flex',
    '弹性':'1 1 auto',
    '最小高度':0,
})} }}

{前缀}.unavailable{{ {样式({
    '外边距':0,
    '内边距':f'12{像素}',
    '颜色':变量('dsw-alias-label-tertiary'),
    '字号':f'var(--dsh-content-font-size-secondary, 13{像素})',
})} }}

/* Keep the title's icon and text in dockkit's flex row while retaining occurrence markers. */
{前缀}.tabTitle{{ {样式({
    '显示':'contents',
})} }}

{前缀}.tabBody{{ {样式({
    '显示':'flex',
    '弹性方向':'column',
    '高度':'100%',
    '最小高度':0,
    '最小宽度':0,
    '溢出':'hidden',
})} }}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'右侧侧栏样式',
}]

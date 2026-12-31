'吐司的样式。选择器写成成品，自带 data-dsh-css 前缀，不经编译'
lazy from pywebbridge.样式 import 样式,css变量 as 变量,像素,毫秒,视口宽

__all__=['样式模块','所有样式']

样式模块='toast'
前缀=f'[data-dsh-css="{样式模块}"]'

#淡出延迟由组件写入 --dsh-toast-hold；时长与 FADE_MS 对齐
样式文本=f'''
{前缀}.toast{{ {样式({
    '定位':'fixed','上':f'40{像素}','左':'50%',
    '层叠顺序':1100,'指针事件':'none',
    '显示':'flex','交叉轴对齐':'center','间距':f'10{像素}',
    '宽度':'max-content',
    '最大宽度':f'min(640{像素}, calc(100{视口宽} - 48{像素}))',
    '内边距':f'12{像素} 16{像素}',
    '边框圆角':变量('dsw-radius-lg'),
    '背景':变量('dsw-alias-toast-bg'),
    '颜色':变量('dsw-alias-toast-label'),
    '字号':f'14{像素}','行高':f'22{像素}',
    '盒阴影':变量('dsw-shadow-lv3'),
    '变换':'translateX(-50%)',
    '动画':f'dsh-toast-in 160{毫秒} ease-out, dsh-toast-fade 1000{毫秒} ease var(--dsh-toast-hold, 3000ms) forwards',
})} }}

{前缀}.icon{{ {样式({
    '显示':'grid','项目简写对齐':'center','弹性':'none',
    '颜色':变量('dsw-alias-state-warn-label'),
})} }}

{前缀}.icon.success{{ {样式({
    '颜色':变量('dsw-alias-state-success-primary'),
})} }}

{前缀}.text{{ {样式({'最小宽度':0})} }}

{前缀}.action{{ {样式({
    '显示':'inline','内边距':0,'边框':0,'背景':'none',
    '颜色':变量('dsw-static-deepseek-400'),
    '字体':'inherit','光标':'pointer',
    '行向外边距':f'3{像素}','指针事件':'auto',
})} }}

{前缀}.action:hover{{ {样式({'不透明度':0.8})} }}

@keyframes dsh-toast-in{{
    from{{ {样式({
        '不透明度':0,'变换':f'translate(-50%, -6{像素})',
    })} }}
    to{{ {样式({
        '不透明度':1,'变换':'translate(-50%, 0)',
    })} }}
}}

@keyframes dsh-toast-fade{{
    to{{ {样式({'不透明度':0,'可见性':'hidden'})} }}
}}

@media (prefers-reduced-motion: reduce){{
    {前缀}.toast{{ {样式({
        '动画':f'dsh-toast-fade 1000{毫秒} ease var(--dsh-toast-hold, 3000ms) forwards',
    })} }}
}}
'''

所有样式=[{
    '样式类型':'css字符串',
    '内容':样式文本,
    'ID':'吐司样式',
}]

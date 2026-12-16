'安装目标：把已校验的精确版本翻成 pnpm 接受的安装说明'

__all__=('市场安装目标',)

def 市场安装目标(名称,版本):
    '安装一个精确版本：npm 是 name@version；Git 是钉住提交的 git+https，包目录带 path:'
    来源=版本['source']
    if 来源['type']=='npm':
        结果={'spec':名称+'@'+版本['version']}
        if 'registry' in 来源:
            结果['registry']=来源['registry']
        return 结果
    仓库=来源['url'] if 来源['url'].endswith('.git') else 来源['url']+'.git'
    路径段='' if 'path' not in 来源 else '&path:/'+来源['path']
    return {'spec':'git+'+仓库+'#'+来源['commit']+路径段}

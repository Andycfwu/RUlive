const path=require('path')
process.chdir(path.join(__dirname,'..'))
require('../../master-round-5/node_modules/esbuild').buildSync({
 entryPoints:['app.js'],outfile:'build/app.js',bundle:true,minify:true,legalComments:'inline',
 nodePaths:[path.resolve('../master-round-5/node_modules')],target:'es2021'
})

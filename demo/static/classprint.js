// The Print button on a class print (demo/app.py paper_class_print): a file of its
// own because the site's Content-Security-Policy runs no onclick= attribute.
document.querySelector('.print-bar button').addEventListener('click', () => window.print());

/* Federal grants page: the Spanish of sections 5 to 10 (module 'after') loads after the first screen; they wait unseen until it is in. */
(function () {
  const wait = () => document.querySelectorAll('main [data-t-wait]');
  I18N.load('after').then(() => wait().forEach((e) => I18N.apply(e)), (e) => console.error(e)).finally(() => wait().forEach((e) => e.removeAttribute('data-t-wait')));
})();

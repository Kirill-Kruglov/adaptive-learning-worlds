export const button = (label, key, attributes = '') =>
  '<button type="button" class="control" data-key="' + key + '" ' + attributes + '>' + label + '</button>';

export const image = (source) => '<img src="' + source + '" alt="" draggable="false">';
export const pressed = (value) => ' aria-pressed="' + Boolean(value) + '"';
export const disabled = (condition) => condition ? ' disabled' : '';

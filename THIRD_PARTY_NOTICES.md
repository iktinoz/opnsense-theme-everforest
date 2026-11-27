# Third-party notices

The themes in this package are built from the OPNsense core theme sources.
The colors are replaced with the Everforest palette; nothing else is changed.
`scripts/build.py` copies this file, the project `LICENSE` and the OPNsense
core license into every theme folder as `LICENSE`.

| Component | Used for | License | Copyright |
|---|---|---|---|
| [Everforest](https://github.com/sainnhe/everforest) | Color palette (`scss/palette.json`) | MIT | Copyright (c) 2019 sainnhe |
| [OPNsense core](https://github.com/opnsense/core) | Theme SCSS sources, plain CSS files, logos, `theme.js` | BSD-2-Clause | Copyright (c) 2014-2026 Deciso B.V. and others, see `LICENSE.opnsense-core` |
| [Bootstrap 3](https://github.com/twbs/bootstrap/tree/v3.4.1) | SCSS partials in the core sources | MIT | Copyright (c) 2011-2019 Twitter, Inc. |
| [bootstrap-select](https://github.com/snapappointments/bootstrap-select) | `bootstrap-select.css` | MIT | Copyright (c) 2012-2018 SnapAppointments, LLC; Copyright (c) 2013-2014 bootstrap-select |
| [bootstrap3-dialog](https://github.com/nakupanda/bootstrap3-dialog) | `bootstrap-dialog.css` | MIT | The repository names no copyright holder; its README says "Licensed under The MIT License." |
| [jquery-bootgrid](https://github.com/rstaib/jquery-bootgrid) | `jquery.bootgrid.css` | MIT | Copyright (c) 2014-2015 Rafael J. Staib |
| [Tokenize2](https://github.com/zellerda/Tokenize2) | `tokenize2.css` | BSD-3-Clause | Copyright (c) 2005-2016, DragonOfMercy |
| [NVD3](https://github.com/novus/nvd3) | `nv.d3.css` (modified: colors changed) | Apache-2.0 | Copyright (c) 2011-2014 Novus Partners, Inc. |

The Apache License 2.0 text is in `licenses/Apache-2.0.txt` in the source
repository and at the end of the `LICENSE` file in every theme folder.

## MIT License (Everforest, Bootstrap, bootstrap-select, bootstrap3-dialog, jquery-bootgrid)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## BSD 3-Clause License (Tokenize2)

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.
2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.
3. Neither the name of the copyright holder nor the names of its contributors
   may be used to endorse or promote products derived from this software
   without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE
FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL
DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR
SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER
CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY,
OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.

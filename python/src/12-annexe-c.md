# Annexe C : Bibliographie et sources primaires

<!-- ESSENTIEL:DEBUT -->
## En bref

Les sources ci-dessous sont les documentations officielles et ouvrages de référence à privilégier. Les versions, les API et les bonnes pratiques évoluent : vérifiez toujours la documentation de la version utilisée par votre projet. - Python, documentation officielle : <https://docs.python.org/3/>
- Python, *The Python Tutorial* : <https://docs.python.org/3/tutorial/>
- PEP 8, *Style Guide for Python Code* : <https://peps.python.org/pep-0008/>
- PEP 257, *Docstring Conventions* : <https://peps.python.org/pep-0257/>
- PEP 484, *Type Hints* : <https://peps.python.org/pep-0484/>
- PEP 544, *Protocols: Structural subtyping* : <https://peps.python.org/pep-0544/>
- PEP 557, *Data Classes* : <https://peps.python.org/pep-0557/>
- PEP 604, *Allow writing union types as X | Y* : <https://peps.python.org/pep-0604/>
- PEP 612, *Parameter Specification Variables* : <https://peps.python.org/pep-0612/>
- Python, *Typing specification* : <https://typing.readthedocs.io/en/latest/spec/>
- Luciano Ramalho, *Fluent Python* (2e édition, O'Reilly)
- Brett Slatkin, *Effective Python* (3e édition, Addison-Wesley)

## Parcours du chapitre

- C.1 Langage Python et typage
- C.2 Packaging, uv et reproductibilité
- C.3 Pydantic et configuration
- C.4 Données, formats et qualité
- C.5 Tests, qualité et CI/CD
- C.6 Concurrence et réseau
- C.7 Sécurité et supply chain
- C.8 Performance, architecture et exploitation
<!-- ESSENTIEL:FIN -->

<!-- DETAIL:DEBUT -->
Les sources ci-dessous sont les documentations officielles et ouvrages de référence à privilégier. Les versions, les API et les bonnes pratiques évoluent : vérifiez toujours la documentation de la version utilisée par votre projet.

## C.1 Langage Python et typage

- Python, documentation officielle : <https://docs.python.org/3/>
- Python, *The Python Tutorial* : <https://docs.python.org/3/tutorial/>
- PEP 8, *Style Guide for Python Code* : <https://peps.python.org/pep-0008/>
- PEP 257, *Docstring Conventions* : <https://peps.python.org/pep-0257/>
- PEP 484, *Type Hints* : <https://peps.python.org/pep-0484/>
- PEP 544, *Protocols: Structural subtyping* : <https://peps.python.org/pep-0544/>
- PEP 557, *Data Classes* : <https://peps.python.org/pep-0557/>
- PEP 604, *Allow writing union types as X | Y* : <https://peps.python.org/pep-0604/>
- PEP 612, *Parameter Specification Variables* : <https://peps.python.org/pep-0612/>
- Python, *Typing specification* : <https://typing.readthedocs.io/en/latest/spec/>
- Luciano Ramalho, *Fluent Python* (2e édition, O'Reilly)
- Brett Slatkin, *Effective Python* (3e édition, Addison-Wesley)

## C.2 Packaging, uv et reproductibilité

- uv, documentation officielle : <https://docs.astral.sh/uv/>
- uv, *Working on projects* et *Locking* : <https://docs.astral.sh/uv/concepts/projects/>
- Python Packaging Authority, guide utilisateur : <https://packaging.python.org/en/latest/>
- PEP 517, *A build-system independent format for source trees* : <https://peps.python.org/pep-0517/>
- PEP 621, *Storing project metadata in pyproject.toml* : <https://peps.python.org/pep-0621/>
- PEP 723, *Inline script metadata* : <https://peps.python.org/pep-0723/>
- Semantic Versioning : <https://semver.org/>
- Keep a Changelog : <https://keepachangelog.com/>

## C.3 Pydantic et configuration

- Pydantic, documentation v2 : <https://docs.pydantic.dev/latest/>
- Pydantic, *Migration guide* v1 vers v2 : <https://docs.pydantic.dev/latest/migration/>
- Pydantic, *Validators* : <https://docs.pydantic.dev/latest/concepts/validators/>
- Pydantic, *Unions* et *Discriminated unions* : <https://docs.pydantic.dev/latest/concepts/unions/>
- Pydantic, *Serialization* et *JSON Schema* : <https://docs.pydantic.dev/latest/concepts/serialization/>
- pydantic-settings, documentation : <https://docs.pydantic.dev/latest/concepts/pydantic_settings/>
- JSON Schema : <https://json-schema.org/>

## C.4 Données, formats et qualité

- pandas, documentation : <https://pandas.pydata.org/docs/>
- pandas, *User Guide* : <https://pandas.pydata.org/docs/user_guide/index.html>
- Polars, documentation : <https://docs.pola.rs/>
- DuckDB, documentation : <https://duckdb.org/docs/>
- Apache Arrow, documentation Python : <https://arrow.apache.org/docs/python/>
- Apache Parquet, documentation : <https://parquet.apache.org/docs/>
- Great Expectations, documentation qualité des données : <https://docs.greatexpectations.io/>
- Open Data Contract Standard : <https://bitol-io.github.io/open-data-contract-standard/>

## C.5 Tests, qualité et CI/CD

- pytest, documentation : <https://docs.pytest.org/en/stable/>
- Python, `unittest` : <https://docs.python.org/3/library/unittest.html>
- Python, `unittest.mock` : <https://docs.python.org/3/library/unittest.mock.html>
- Ruff, documentation : <https://docs.astral.sh/ruff/>
- mypy, documentation : <https://mypy.readthedocs.io/en/stable/>
- Pyright, documentation : <https://microsoft.github.io/pyright/>
- Coverage.py : <https://coverage.readthedocs.io/>
- Hypothesis, tests basés sur les propriétés : <https://hypothesis.readthedocs.io/>
- pre-commit : <https://pre-commit.com/>
- GitHub Actions, documentation : <https://docs.github.com/en/actions>
- `astral-sh/setup-uv` : <https://github.com/astral-sh/setup-uv>
- Renovate, documentation : <https://docs.renovatebot.com/>

## C.6 Concurrence et réseau

- Python, `asyncio` : <https://docs.python.org/3/library/asyncio.html>
- Python, `concurrent.futures` : <https://docs.python.org/3/library/concurrent.futures.html>
- Python, `threading` : <https://docs.python.org/3/library/threading.html>
- Python, `multiprocessing` : <https://docs.python.org/3/library/multiprocessing.html>
- HTTPX, client HTTP sync/async : <https://www.python-httpx.org/>
- RFC 9110, *HTTP Semantics* : <https://www.rfc-editor.org/rfc/rfc9110>

## C.7 Sécurité et supply chain

- OWASP, *Top 10* : <https://owasp.org/www-project-top-ten/>
- OWASP, *Cheat Sheet Series* : <https://cheatsheetseries.owasp.org/>
- OWASP, *Injection Prevention* : <https://cheatsheetseries.owasp.org/cheatsheets/Injection_Prevention_Cheat_Sheet.html>
- OWASP, *OS Command Injection Defense* : <https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html>
- OWASP, *Deserialization* : <https://cheatsheetseries.owasp.org/cheatsheets/Deserialization_Cheat_Sheet.html>
- OWASP, *Secrets Management* : <https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html>
- OWASP, *Server Side Request Forgery Prevention* : <https://cheatsheetseries.owasp.org/cheatsheets/Server_Side_Request_Forgery_Prevention_Cheat_Sheet.html>
- Python, *Security considerations* : <https://docs.python.org/3/library/security_warnings.html>
- PyPA, `pip-audit` : <https://pypi.org/project/pip-audit/>
- SLSA, cadre de sécurité de la chaîne d'approvisionnement : <https://slsa.dev/>
- CycloneDX, format SBOM : <https://cyclonedx.org/>
- SPDX, standard SBOM et licences : <https://spdx.dev/>
- ANSSI, guides d'hygiène numérique : <https://www.ssi.gouv.fr/guide/>

## C.8 Performance, architecture et exploitation

- Python, `cProfile` et `pstats` : <https://docs.python.org/3/library/profile.html>
- Python, `timeit` : <https://docs.python.org/3/library/timeit.html>
- Python, `tracemalloc` : <https://docs.python.org/3/library/tracemalloc.html>
- Memray, profileur mémoire : <https://github.com/bloomberg/memray>
- py-spy, profileur d'échantillonnage : <https://github.com/benfred/py-spy>
- The Twelve-Factor App : <https://12factor.net/>
- Google, *Site Reliability Engineering* : <https://sre.google/sre-book/table-of-contents/>
- Google, *The Site Reliability Workbook* : <https://sre.google/workbook/table-of-contents/>
- Michael Nygard, *Release It!* (2e édition, Pragmatic Bookshelf)
<!-- DETAIL:FIN -->

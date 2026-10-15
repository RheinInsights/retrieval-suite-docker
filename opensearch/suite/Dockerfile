# ---- Stage 1: pull the jar and the certs folder out of the release zip ----
FROM eclipse-temurin:21-jdk-ubi10-minimal AS unpack
# Release zip(s) in ./suite, as file name pattern. With several matching zips the highest
# version is used (1.24.1rc1 < 1.24.1rc2 < 1.24.1).
ARG SUITE_ZIP=rheininsights-retrieval-suite-*.zip
# File name (glob allowed) of the application jar inside the zip
ARG SUITE_JAR=*.jar
COPY . /src/
SHELL ["/bin/bash", "-c"]
RUN shopt -s globstar nullglob \
    && zips=(/src/${SUITE_ZIP}) \
    && if (( ${#zips[@]} == 0 )); then \
         echo "No release zip matching '${SUITE_ZIP}' in ./suite"; \
         echo "Get the Retrieval Suite and a trial license from the RheinInsights customer portal:"; \
         echo "  https://www.rheininsights.com/en/customer-portal.php"; \
         echo "Access is approved by RheinInsights and can take some time."; \
         exit 1; \
       fi \
    && zip=$(for z in "${zips[@]}"; do n=${z##*/}; printf '%s\t%s\n' "${n//rc/\~rc}" "$z"; done \
             | sort -V | tail -n 1 | cut -f 2) \
    && echo "Using ${zip##*/} (newest of ${#zips[@]} matching zip(s))" \
    && mkdir /unpack && cd /unpack && jar xf "$zip" \
    && jars=(/unpack/**/${SUITE_JAR}) \
    && if (( ${#jars[@]} != 1 )); then \
         echo "Expected exactly one jar matching '${SUITE_JAR}' in ${zip##*/}, found ${#jars[@]}:"; \
         printf '  %s\n' "${jars[@]}"; \
         echo "Set SUITE_JAR in .env to the exact file name."; \
         exit 1; \
       fi \
    && mv "${jars[0]}" /app.jar \
    && crts=(/unpack/**/certs/RIHTTPSCertrificate.crt) \
    && if (( ${#crts[@]} != 1 )); then \
         echo "Expected exactly one certs/RIHTTPSCertrificate.crt in ${zip##*/}, found ${#crts[@]}:"; \
         printf '  %s\n' "${crts[@]}"; \
         exit 1; \
       fi \
    && certs_dir=$(dirname "${crts[0]}") \
    && if [[ ! -f "$certs_dir/RIHTTPSCertrificate.key" ]]; then \
         echo "RIHTTPSCertrificate.key missing next to $certs_dir/RIHTTPSCertrificate.crt in ${zip##*/}"; \
         exit 1; \
       fi \
    && cp -a "$certs_dir" /certs

# ---- Stage 2: runtime ----
FROM eclipse-temurin:21-jdk-ubi10-minimal
LABEL "com.rheininsights"="RheinInsights GmbH"
COPY --from=unpack /app.jar app.jar
# Certificates from the zip's certs folder (incl. RIHTTPSCertrificate.crt / .key) ...
COPY --from=unpack /certs/ /certs/
# ... plus local files from ./certs, e.g. the license key RIPublicKey.jks; same names replace the zip's
COPY certs/ /certs/
EXPOSE 443
VOLUME ["/store"]
VOLUME ["/logs"]
VOLUME ["/config"]
ENTRYPOINT ["java","-jar","/app.jar"]

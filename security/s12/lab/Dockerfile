FROM mcr.microsoft.com/dotnet/sdk:10.0-noble AS build
WORKDIR /source
COPY src/LabDast.Api/ src/LabDast.Api/
RUN dotnet restore src/LabDast.Api/LabDast.Api.csproj
RUN dotnet publish src/LabDast.Api/LabDast.Api.csproj -c Release --no-restore -o /out

FROM mcr.microsoft.com/dotnet/aspnet:10.0-noble
ARG BUILD_REVISION=unrecorded
LABEL org.opencontainers.image.title="lab-dast" \
      org.opencontainers.image.revision="$BUILD_REVISION"
WORKDIR /app
COPY --from=build /out/ ./
USER $APP_UID
EXPOSE 8080
ENV ASPNETCORE_URLS=http://+:8080
ENTRYPOINT ["dotnet", "LabDast.Api.dll"]
